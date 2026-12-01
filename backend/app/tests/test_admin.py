"""Admin contracts against a disposable database; no CV/GPU jobs are executed."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import db, security
from app.api import admin, auth, authz


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'admin.sqlite3')
    monkeypatch.setattr(security, 'JWT_SECRET_KEY', 'a' * 48)
    db.init_db()
    with db.connect() as con:
        for uid, role in [('admin', 'ADMIN'), ('admin2', 'ADMIN'), ('learner', 'LEARNER'), ('coach', 'COACH')]:
            con.execute('INSERT INTO users(id,name,email,password_hash,role,status,created_at) VALUES(?,?,?,?,?,?,?)',
                        (uid, uid, f'{uid}@example.com', security.hash_password('long-password-1'), role, 'active', db.now()))
        con.execute("INSERT INTO videos(id,filename,path,uploaded_at,user_id) VALUES('video','match.mp4','/private/path',1,'learner')")
        for jid, kind, status in [('failed', 'pass1', 'error'), ('range', 'pass2_range_test', 'error')]:
            con.execute('INSERT INTO jobs(id,video_id,kind,status,created_at,updated_at) VALUES(?,?,?,?,?,?)', (jid, 'video', kind, status, 1, 1))
    app = FastAPI()
    app.middleware('http')(authz.authenticate_request)
    app.include_router(admin.router, prefix='/api')
    app.include_router(auth.router, prefix='/api')
    with TestClient(app) as instance:
        yield instance


def headers(uid='admin', role='ADMIN', version=0):
    return {'Authorization': 'Bearer ' + security.create_access_token({'id': uid, 'role': role, 'auth_version': version})}


def test_all_admin_endpoints_reject_non_admin_and_missing_sessions(client):
    for route in ['overview', 'users', 'users/learner', 'videos', 'videos/video', 'jobs', 'audit', 'system']:
        assert client.get(f'/api/admin/{route}').status_code == 401
        for uid, role in [('learner', 'LEARNER'), ('coach', 'COACH')]:
            assert client.get(f'/api/admin/{route}', headers=headers(uid, role)).status_code == 403
    assert client.patch('/api/admin/users/admin', headers=headers('learner', 'LEARNER'), json={'role': 'ADMIN', 'reason': 'bypass'}).status_code == 403
    assert client.post('/api/admin/jobs/failed/retry', headers=headers('coach', 'COACH'), json={'reason': 'bypass'}).status_code == 403


def test_lists_filters_pagination_details_and_no_private_columns(client):
    response = client.get('/api/admin/users?q=learner&role=LEARNER', headers=headers())
    assert response.status_code == 200
    assert response.json()['total'] == 1
    assert response.json()['items'][0]['video_count'] == 1
    for route in ['users', 'users/learner', 'videos', 'videos/video', 'jobs']:
        payload = client.get('/api/admin/' + route, headers=headers()).text
        assert 'password_hash' not in payload and '/private/path' not in payload
    assert client.get('/api/admin/users?page_size=1&page=2', headers=headers()).json()['page'] == 2
    assert len(client.get('/api/admin/users?page_size=1', headers=headers()).json()['items']) == 1
    assert client.get('/api/admin/videos?owner=admin', headers=headers()).json()['total'] == 0
    assert client.get('/api/admin/videos?status=error', headers=headers()).json()['total'] == 1
    assert client.get('/api/admin/videos?status=unprocessed', headers=headers()).json()['total'] == 0
    assert client.get('/api/admin/videos?since=2', headers=headers()).json()['total'] == 0
    assert client.get('/api/admin/videos?since=2&until=1', headers=headers()).status_code == 422
    assert client.get('/api/admin/jobs?status=error', headers=headers()).json()['total'] == 2
    assert client.get('/api/admin/users?page=0', headers=headers()).status_code == 422
    assert client.get('/api/admin/users/no-user', headers=headers()).status_code == 404
    assert client.get('/api/admin/videos/no-video', headers=headers()).status_code == 404


def test_account_change_audit_and_old_session_revocation_after_reenable(client):
    old = headers('learner', 'LEARNER')
    assert client.get('/api/auth/me', headers=old).status_code == 200
    for status in ['disabled', 'active']:
        response = client.patch('/api/admin/users/learner', headers=headers(), json={'status': status, 'reason': 'Support request'})
        assert response.status_code == 200
        assert client.get('/api/auth/me', headers=old).status_code == 401
    response = client.post('/api/auth/login', json={'email': 'learner@example.com', 'password': 'long-password-1'})
    assert response.status_code == 200
    fresh = {'Authorization': 'Bearer ' + response.json()['access_token']}
    assert client.get('/api/auth/me', headers=fresh).status_code == 200
    assert client.get('/api/admin/audit?q=account.update', headers=headers()).json()['total'] == 2
    response = client.patch('/api/admin/users/learner', headers=headers(), json={'role': 'COACH', 'reason': 'Coach approved'})
    assert response.status_code == 200
    assert client.get('/api/auth/me', headers=fresh).status_code == 401


def test_self_protection_validation_and_atomic_failure(client):
    for change in [{'role': 'LEARNER'}, {'status': 'disabled'}]:
        assert client.patch('/api/admin/users/admin', headers=headers(), json={**change, 'reason': 'test reason'}).status_code == 409
    for change in [{'role': 'ROOT', 'reason': 'test'}, {'status': 'disabled', 'reason': '   '}, {'reason': 'test'}]:
        assert client.patch('/api/admin/users/learner', headers=headers(), json=change).status_code == 422
    assert client.get('/api/admin/audit', headers=headers()).json()['total'] == 0


def test_job_actions_use_existing_runner_and_refuse_unsupported_modes(client, monkeypatch):
    from app import pipeline
    monkeypatch.setattr(admin.config, 'RUN_PROCESSING', True)
    submitted = []
    monkeypatch.setattr(pipeline, 'reprocess', lambda video, kind: submitted.append((video, kind)) or {'job_id': 'new-job'})
    assert client.post('/api/admin/jobs/failed/retry', headers=headers(), json={'reason': 'Retry failed pass'}).status_code == 200
    assert submitted == [('video', 'pass1')]
    assert client.post('/api/admin/jobs/range/retry', headers=headers(), json={'reason': 'Retry range'}).status_code == 409
    with db.connect() as con:
        con.execute("INSERT INTO jobs(id,video_id,kind,status,created_at,updated_at) VALUES('busy','video','pass2','running',1,1)")
    assert client.post('/api/admin/jobs/failed/retry', headers=headers(), json={'reason': 'Duplicate request'}).status_code == 409
    monkeypatch.setattr(admin.runner, 'cancel', lambda job_id: job_id == 'busy')
    assert client.post('/api/admin/jobs/busy/cancel', headers=headers(), json={'reason': 'Stop processing'}).status_code == 200
    monkeypatch.setattr(admin.config, 'RUN_PROCESSING', False)
    assert client.post('/api/admin/jobs/failed/retry', headers=headers(), json={'reason': 'Remote request'}).status_code == 409
    assert client.get('/api/admin/audit', headers=headers()).json()['total'] == 2


def test_admin_migration_preserves_data_is_idempotent_and_backs_up(tmp_path, monkeypatch):
    import sqlite3
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'old.db')
    with sqlite3.connect(db.DB_PATH) as con:
        con.execute("CREATE TABLE users(id TEXT PRIMARY KEY,name TEXT,email TEXT,password_hash TEXT,role TEXT,status TEXT,created_at REAL)")
        con.execute("INSERT INTO users VALUES('old','Old','old@example.com','hash','LEARNER','active',1)")
    db.init_db()
    db.init_db()
    with db.connect() as con:
        assert con.execute("SELECT auth_version FROM users WHERE id='old'").fetchone()[0] == 0
        assert con.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 1
    backups = list(tmp_path.glob('old.pre-admin-*.db'))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as con:
        assert con.execute("SELECT id FROM users").fetchone()[0] == 'old'


def test_cancel_queued_job_on_real_runner_keeps_existing_video(client, monkeypatch):
    from app.jobs import JobRunner
    local_runner = JobRunner()
    monkeypatch.setattr(admin, 'runner', local_runner)
    monkeypatch.setattr(admin.config, 'RUN_PROCESSING', True)
    job_id = local_runner.submit('video', 'pass2', lambda handle: None)
    response = client.post(f'/api/admin/jobs/{job_id}/cancel', headers=headers(), json={'reason': 'Stop queued review'})
    assert response.status_code == 200
    with db.connect() as con:
        assert con.execute('SELECT status FROM jobs WHERE id=?', (job_id,)).fetchone()[0] == 'cancelled'
        assert con.execute("SELECT COUNT(*) FROM videos WHERE id='video'").fetchone()[0] == 1
    assert client.get('/api/admin/audit?q=job.cancel', headers=headers()).json()['total'] == 1
