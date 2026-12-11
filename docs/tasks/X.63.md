# X.63 — Chỉ kiểm tra pha6 có kết thúc phân tích sớm

Trạng thái: `DONE` cho audit chỉ đọc, 2026-12-08. BUG-0074 còn `OPEN`; sửa sản phẩm không thuộc phạm vi được yêu cầu trong lượt này.

## Phạm vi và giới hạn người dùng

Người dùng báo pha6 chưa đánh xong đã hết phân tích, ảnhframe3043/1:41,42,thẻ1:41–1:55/13,5s. Yêu cầu rõ **chưa sửa, chỉ kiểm tra**. Không đổi runtime,source labels,review bounds,overlay hoặc derived/liveDB; khôngpublish/rebuild/queue model. Chỉđọc nguồn/metadata, ghi bằngchứng audit/docs trongignoreddata/debug/x63 vàhồsơ.

Baseline đãpublish X.62 có25pha; pha6 chưađổi:3042–3448,ball/trajectory_end3433,player_end3448. Phải xem tiếp qua3448,không giảđịnh last detection làđiểm kếtthúc. Giữmọicorrection/IDsv15/clipkhác.

## Kế hoạch kiểm tra

1. Đối chiếu metadata hiệncó/refined source trên bảncopy nếu APIhelper cókhảnăngself-heal; liveDB chỉSELECT/fingerprint. Audit source quanh1:50–2:06 vàframechi tiết trước/sau3448,địnhlaststroke/lastball/pointend cóảnh.
2. Phân biệt playbackend3448 vớiballcut3433/playercut3448; đọc diagnosticsrefine/terminal/confidence vàframecoveragePass2 sauend. Xácđịnh lỗi/độchắcchắn từdữliệu,không dùng threshold đểkếtluậnchưaquan sát.
3. Nếu xácnhậnbug,ghi sổbugvàđềxuấtphạmvisửanhưngkhôngtriểnkhai tronglượtnày. Báocáo mốc nguồn/codepath,nhữnggìchưachắc vàgiữkếtquảhiệntại. Kiểmtra fingerprinttrước/sau đểchứngminh khôngđổi phân tích.

## Tiêu chí audit

- Cóảnhnguồn quanhđiểmbịcắt vàphầnvẫnđánhnếucó,phânbiệtrõ3loạicutoff.
- Giải thích nguyênnhân dựatrêncode/metadata với độchắcchắn phùhợp.
- Không có thayđổi phântích hoặc runtime;ghi fingerprint/evidence vàbáocáochongười dùng.

## Nhật ký

- Bắtđầu2026-12-08;đãđọcAGENTS vàtôntrọnggiớihạnread-only. Task lõi,khôngdùngrepo/model/dữliệungoài hoặcđườngdẫnpickleball-unified.
- Audit source3270–3780 step15 và3424–3517 step3: cutoffplayback3448/114,933s bỏđoạnbóngcuốisânxa3473–3480;lastbounce ở3474/115,8s theođảochiềuchuyểnđộngảnh. Không khẳngđịnh cóthêmcúđánh sau3448;phầnthiếuđượcxácnhận làđuôichuyểnđộng/landingcuốisau cútrảP2 quanh3420–3424.
- Refiner nguồn KHÔNG hếtở3448: record3042–4282/101,4–142,733s,cùngwindow89cff864… cómean_p_live0,78. Purehelper trim_active_play_spans_with_ball_end trên1241entries current SELECT-ro tái hiện [[3042,3448,3433],[3724,4282,4149]],full_explicit_terminal=None. Khôngthiếu sourceframe3400–3520;khôngphảiPass2khôngxửlýđuôivideo.
- Sau3433,chuỗiworld/ballbịmất/nhậnyếu,lầnđo3474–3479 cóworldngoàigiớihạnsân vàbịloạikhỏiin-court-run. TAIL_OUT_S=0,5(15frame) cộngvàolast_in3433→end3448;do đây khôngphảiruncuối trongrecord,nên nhánhspan_idxkhônggiữđếnrefinedend. _confirmed_terminalkhôngxácnhậnđiểmchết nhưng vẫnchoend=b cho runcũ. Đây là phânđoạntừkhe detection,khácvớifalse-displaycut3974 củaX.61.
- Đã xemcropnative3469–3480 step1: bóngđi xuống3471–3474 vàđổihướnglên3475+,vùngngoàibaselinesânxa. Mốc landing≈3474/1:55,80;playbackend3448cắthụt26frame≈0,867s,ballcut3433cắthụt41frame≈1,367s. Đây làđoạnbóngcuốibịthiếu,khôngphátbiểu cóthêmmộtlượtđánhsaumốc1:55.
- Đã ghi BUG-0074 OPEN kèmnguyênnhân/đềxuấtphạmvisửa,khôngtriểnkhai vìngười dùngnóirõchưasửa. Tiêu chí audit độc lập đãđạt: nguồnảnh,3cutoffs,codepath vàreplaythuầnđềukhớp. Không có bug trongquytrìnhaudit; bug sảnphẩmđểOPENcholượtsửa riêng,khôngclaimđãkhắcphục.
- Reviewđọcxong,đối chiếufingerprinttrước/sau8video,hashrefine/5runtimefiles vàstat sourcevideođềubấtbiến. Evidenceintegrity-after.json PASS. Không chạybuild/testsuitevìkhôngsửaruntime; đãchạyhelperthuần trênbảnsaoentriesđọcSQLmode=ro vàkiểmtradiffdocs. Kếtthúcaudit2026-12-08,khôngcommit/push/restart/publish.

## Bằng chứng

- Ignored `data/debug/x63/`: before-integrity.json/integrity-after.json,records/labels/entries/diagnostic.json;context-*.jpg/cut-*.jpg/end-*.jpg,last-bounce-0/1.jpg,raw-3448.jpg/raw-3474.jpg. `audit.py`/`detail.py` chỉSELECT-ro vàoDB,đọcvideo/refine vàxuấtartefactcục bộ.
- Codereference: `backend/app/rallyanalysis/active_play.py` TAIL_OUT_S/DEAD_GAP_SPLIT_S,expandedruns vàspan_end conditional trongtrim_active_play_spans_with_ball_end;khôngsửa cácfile này. Khi người dùngcho sửa,cầnchốtđiểm cuối/sourceframesvàảnhchứngminh trướcproposalcụthể,giữcorrections7/13/drop16/IDs25pha.
