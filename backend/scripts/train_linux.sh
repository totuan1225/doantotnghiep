#!/usr/bin/env bash
# Run from the PickleIQ root. This helper never promotes a checkpoint.
set -euo pipefail
die() { printf '%s\n' "$*" >&2; exit 1; }
usage() {
    cat <<'HELP'
bash backend/scripts/train_linux.sh setup | check | list
bash backend/scripts/train_linux.sh export RUN TRAIN_ID... --val VAL_ID...
bash backend/scripts/train_linux.sh smoke RUN
bash backend/scripts/train_linux.sh train RUN [EPOCHS] [BATCH_SIZE]
bash backend/scripts/train_linux.sh eval RUN VIDEO_ID
bash backend/scripts/train_linux.sh test RUN VIDEO_ID
HELP
}
[[ -f backend/scripts/finetune_tracknet.py ]] || die "Chạy tại thư mục gốc PickleIQ."
cmd=${1:-help}
case "$cmd" in
    help|-h|--help) usage; exit 0 ;;
    setup|check|list|export|smoke|train|eval|test) shift ;;
    *) usage; exit 2 ;;
esac
export HW_PROFILE=cuda
py="$PWD/.venv/bin/python"
scripts=backend/scripts
if [[ $cmd == setup ]]; then
    [[ -x $py ]] || python3.12 -m venv .venv
    "$py" -m pip install torch==2.10.0 torchvision==0.25.0 --index-url https://download.pytorch.org/whl/cu128
    "$py" -m pip install -r backend/requirements_cuda.txt 'PyJWT>=2.9,<3' \
        'pwdlib[argon2,bcrypt]>=0.2,<1' 'openai>=1.50.0' gdown pytest
    "$py" -m pip check
fi
[[ -x $py ]] || die "Thiếu .venv. Chạy setup trước."
data=$("$py" -c 'from backend.app.config import DATA_DIR; print(DATA_DIR.resolve())')
base="$data/training"
weights="$base/wasb_tracknetv2_tennis.pth.tar"
# WASB-SBDT MODEL_ZOO.md, TrackNetV2 tennis. Check the file before torch.load.
digest=f9995157411550c9f5a829e6fa58d2d7c276912fa9b02e5509c199f91b37a51d
verify_weights() {
    printf '%s  %s\n' "$digest" "$1" | sha256sum --check --status || die "Checkpoint thiếu hoặc khác SHA-256. Kiểm tra lại nguồn tải."
}
if [[ $cmd == setup && ! -e $weights ]]; then
    mkdir -p "$base"
    tmp=$(mktemp "$base/weights.XXXXXXXX")
    trap 'rm -f -- "$tmp"' EXIT
    curl -fLsS --retry 2 -o "$tmp" 'https://drive.google.com/uc?export=download&id=1BCnmvDX-LZpbkk4vlMEXMm-uzCoqJzDx'
    verify_weights "$tmp"
    mv -n -- "$tmp" "$weights"
fi
if [[ $cmd == list ]]; then
    "$py" - "$data/app.db" <<'PY'
from pathlib import Path
import sqlite3, sys
p = Path(sys.argv[1])
if not p.is_file():
    sys.exit("Chưa có app.db. Khởi động backend và tải video trong /testing.")
with sqlite3.connect(p.as_uri() + "?mode=ro", uri=True) as db:
    rows = db.execute("""
        SELECT v.id, v.filename, v.fps,
          (SELECT COUNT(DISTINCT frame) FROM ball_corrections WHERE video_id=v.id),
          (SELECT COUNT(*) FROM rally_labels WHERE source='human' AND video_id=v.id),
          EXISTS(SELECT 1 FROM overlays WHERE source='pass2' AND video_id=v.id)
        FROM videos v ORDER BY v.uploaded_at
    """).fetchall()
print("ID | Tệp | FPS | Frame có nhãn bóng | Pha đã gắn nhãn | Có Pass 2")
for row in rows:
    print(*row, sep=" | ")
print(f"{len(rows)} video trong {p}")
PY
    exit 0
fi
if [[ $cmd == setup || $cmd == check || $cmd == smoke || $cmd == train || $cmd == eval || $cmd == test ]]; then
    verify_weights "$weights"
    "$py" - "$weights" <<'PY'
import sys, torch, torchvision, cv2
from backend.app.cv.ball_tracknet import _build_model
from backend.app.cv.device import torch_device
if not torch.cuda.is_available() or torch_device() != 'cuda':
    sys.exit("Không thấy GPU CUDA. Kiểm tra nvidia-smi và torch trong .venv.")
model = _build_model()
state = torch.load(sys.argv[1], map_location='cpu', weights_only=True)['model_state_dict']
model.load_state_dict({k.removeprefix('module.'): t for k, t in state.items()})
with torch.inference_mode():
    y = model.cuda().eval()(torch.zeros(1, 9, 288, 512, device='cuda'))
if tuple(y.shape) != (1, 3, 288, 512) or not torch.isfinite(y).all():
    sys.exit("TrackNet trả kết quả không hợp lệ.")
print("TrackNet OK", torch.__version__, torch.cuda.get_device_name(0), y.device)
PY
    [[ $cmd != check && $cmd != setup ]] || exit 0
fi
[[ ${1:-} =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]] || die "Tên lần chạy chỉ gồm chữ, số, _ hoặc -, ví dụ v1."
run="$base/$1"
shift
ds="$run/dataset"
if [[ $cmd == export ]]; then
    [[ ! -e $run ]] || die "Tên lần chạy đã tồn tại. Chọn tên mới."
    "$py" - "$ds" "$@" <<'PY'
import json, re, sqlite3, subprocess, sys
from pathlib import Path
from backend.app.config import DB_PATH
ds = Path(sys.argv[1])
args = sys.argv[2:]
if args.count('--val') != 1:
    sys.exit('Cần đúng một --val giữa các ID train và validation.')
i = args.index('--val')
train, val = args[:i], args[i+1:]
ids = train + val
if not train or not val or len(set(ids)) != len(ids):
    sys.exit('Cần đủ hai tập, mỗi ID chỉ được xuất hiện một lần.')
if any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', v) for v in ids):
    sys.exit('ID không hợp lệ. Dùng ID từ list, cách nhau bằng dấu cách.')
if not DB_PATH.is_file():
    sys.exit('Chưa có app.db cho bộ dữ liệu này.')
with sqlite3.connect(DB_PATH.resolve().as_uri() + '?mode=ro', uri=True) as db:
    for v in ids:
        row = db.execute('SELECT path FROM videos WHERE id=?', (v,)).fetchone()
        if not row or not row[0] or not Path(row[0]).is_file():
            sys.exit(f'{v} thiếu video cục bộ. Kiểm tra ID và đường dẫn.')
        if not db.execute('SELECT 1 FROM ball_corrections WHERE video_id=? LIMIT 1', (v,)).fetchone():
            sys.exit(f'{v} chưa có nhãn tâm bóng.')
ds.parent.mkdir(parents=True)
subprocess.run([sys.executable, 'backend/scripts/export_tracknet_dataset.py',
                '--video-ids', *ids, '--val-videos', *val, '--out', str(ds)], check=True)
manifest = json.loads((ds / 'manifest.json').read_text())
if manifest['train_videos'] != train or manifest['val_videos'] != val:
    sys.exit('Dữ liệu xuất thiếu video. Kiểm tra clip lỗi và xuất lại với tên mới.')
(ds.parent / 'split.json').write_text(json.dumps({'train': train, 'val': val}, indent=2))
PY
    exit 0
fi
[[ -s $run/split.json && -s $ds/manifest.json ]] || die "Cần export thành công trước."
model="$run/model.pt"
if [[ $cmd == smoke || $cmd == train ]]; then
    epochs=${1:-6}
    batch=${2:-4}
    extra=()
    if [[ $cmd == smoke ]]; then
        epochs=1; batch=1; model="$run/smoke.pt"
        extra=(--limit-train 1 --limit-val 1)
    fi
    [[ $epochs =~ ^[1-9][0-9]*$ && $batch =~ ^[1-9][0-9]*$ ]] || die "Epoch và batch phải là số nguyên dương."
    [[ ! -e $model ]] || die "Checkpoint đã tồn tại. Chọn lần chạy mới để tránh ghi đè."
    "$py" -u "$scripts/finetune_tracknet.py" --dataset "$ds" --pretrained "$weights" \
        --epochs "$epochs" --batch-size "$batch" --lr 1e-5 "${extra[@]}" --out "$model" 2>&1 | tee "$run/$cmd.log"
    [[ -s $model ]] || die "Chưa tạo được checkpoint."
    exit 0
fi
[[ $# == 1 && $1 =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]] || die "Cần một ID video cho mỗi lần đánh giá."
[[ -s $model ]] || die "Cần chạy train trước khi đánh giá."
"$py" - "$run/split.json" "$cmd" "$1" <<'PY'
import json, sys
from pathlib import Path
s = json.loads(Path(sys.argv[1]).read_text())
mode, vid = sys.argv[2:]
if vid in s['train'] or (vid in s['val']) != (mode == 'eval'):
    sys.exit('eval chỉ nhận ID validation. test chỉ nhận ID nằm ngoài train và validation.')
PY
results=$(mktemp -d "$run/$cmd-$1-XXXXXXXX")
echo "$results"
for name in classical pretrained model; do
    flags=(--detector classical)
    if [[ $name != classical ]]; then
        ckpt=$weights
        [[ $name != model ]] || ckpt=$model
        flags=(--detector tracknet --tracknet-weights "$ckpt")
    fi
    "$py" "$scripts/eval_ball_filter.py" --video "$1" "${flags[@]}" --json "$results/$name.json"
    "$py" - "$results/$name.json" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
rows = json.loads(p.read_text()) if p.is_file() else []
if not rows or not rows[0]['gt']['in_windows']:
    sys.exit('Chưa chấm được. Kiểm tra video, hiệu chỉnh sân, Pass 2 và nhãn bóng trong pha.')
PY
done
