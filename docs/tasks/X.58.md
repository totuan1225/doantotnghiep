# X.58 — Tách pha24 và sửa đường bóng đầu pha videopick7

Trạng thái: `DONE`, 2026-12-07.

## Phân tích và phạm vi

- Người dùng báo PHA24 đang gộp hai pha, ảnhsourceframe11849 (~6:35);đường bóng đầu pha bị lỗi. Clipvideopick7,hiện25pha;PHA24 nguồn11848–12774 cần đối chiếu thực tế.
- Giữ physicalIDs v15/P3/P4 đãsửa,25range trừphađượcaudit,correctionPHA2/3,sourcevideo/court/reference và9clipkhác. Bóng:đối chiếu rawball/world/ball_visual vớiảnh,khôngvẽfit đểlấp điểm không đo được. Khôngđổi timestamp cốđịnh.
- Không mượn code/model/dữliệu repo bêncạnh;task lõi ngoài tích hợp,khôngcópickleball-unified.

## Kế hoạch phân tích

- Audit chậm sửa lại nhận định sơ bộ:11848/6:35 cònđangtrảbóng (P1nhặt/trảvềP4),khôngphảirallyđãgiao. Source11946–11963 P4chuẩn bị/thảball/giao từnearleft;12324–12330 P1giao từfarleft choP3. FirstreturnP3chạmnet12068–12078,secondballra phải12573–12576;giữađónhặt/trảball vàchờgiao. Chốt datareview source11848–12774→11940–12090(ball/player12078),12315–12588(ball/player12576),loạiprefix/tail/gap. Khôngextend/đổi timestamp.
- Đườngbóngcũ vẽcảreturntrướclượtgiao,raw11955/56nhầm vùnggiàyP3 nhưnguncertain khôngđủcoarse support. Fastserve11964–11968 rawdịch80–110px/frame,mộtphầnv2uncertain/dứtnét. Trướcdatamutation:thửBallVisualRecoveryv3 hiệncó trênảnh11937–12003,H hiện tại;chỉwriteball_visual11940–11990 nếuobservedpointđúngảnh,giữrawball/world/evt/obs/interp/playersv15 nguyêntrạng. Khôngthayheuristicglobal bằngframeID. Nếuchưarõthìẩn/uncertain,khôngfitmarker.

1. Audit source390–430s,định điểm chết/nhặt-trả/giao mới vàcuối từnglượt;đối chiếuAPI/readiness/contact/ball/rawvisual. Chốt boundaries vàcáchsửa đườngbóng trướccode/data.
2. Dùng review cóprovenance đểtáchpha nếu cóhai lượt thật,giữ các review cũ. Nếu lỗiđầu bóng dođiểmảnhsai/cầu nối đoạnnghỉ,ẩn/loại bằngevidence thíchhợp hoặc sửa renderer/parser nếuhợpđồngsai;khôngtựthay rawđo bằngước lượng.
3. Stage mộtclip cósnapshot/fingerprint;giữID/pose,khôngchạy lại identity;rebuild contacts/coachinglocal/summary/export/heatmap. Review ảnhvàdata rồi publishscoped,rollbackguarded.
4. Tests phùhợp,browserchọnhai pha/tua/auto-skip/sourceFrame/đườngbóngđầu,giữP1–P4 vàcácsửa trước. DONEsauáp dụngthực tế vàreview.

## Tiêu chí

- PHA24 táchđúng hai lượtđánh,loại khoảngnghỉ/nhặt-trả vàđầu/đuôi ngoài pha cóảnhchứngminh.
- Đườngbóngđầu phản ánhảnh đo,khôngnối từpha trước/điểmnhầm.
- Identity/geometry/referenceauthority/sourcevideo/9clipkhác nguyêntrạng;derived vàplayback dùng cùngranges.

## Bug và tiến độ

- Đã publish atomic với `reviewed_labels=True`, source fingerprint `789a962004680a49a6a2a710e2b908efa7580955b0d0cea871a676dcbc44f163` → staged/live `581e5d691e25339a9b5f50c2c1ddf0fc05514dc94a155fd2870f3f307ccb7447`. Kiểm tra lại live API/readiness/heatmap, overlay và reference bằng snapshot; 9 clip khác giữ nguyên. Rollback scoped tại ignored `data/debug/x58/repair/rollback.py`, chỉ áp dụng nếu clip chưa thay đổi tiếp.
- Chrome live 14 nhóm kiểm tra PASS: 26 tiles/adapter segments; chọn PHA24 seek398,02s, PHA25 seek410,52s, PHA26 cũ seek433,72s. Hiển thị tile làm tròn PHA25 thành6:51–7:00, mốc nguồn chính xác vẫn410,5–419,6s. Auto-skip402,95s→410,745345s/PHA25; PHA2 vẫn35,02s, các sửa PHA3/4 trước đó nguyên trạng.
- Canvas/API đúng sourceFrame ở11956/11959/11963/11969: không vẽ head tại foot-glitch11956, head11959/11963/11969 trùng tâm ảnh đo; đã xem ảnhnative11963 vớiP4 đúng người đang giao. Trong chế độ toàn video, canvas trống vàkhông activepha ở11863(prefix trảball),12180(gapnhặtball),12690(tailđãchết). Reload API giữ hai ranges vàfeedback/heatmap loại cùngkhoảng.
- VERIFIED→CLOSED BUG-0067/0068 sau review source, staged/live vàbrowser. Bằng chứng ignored `data/debug/x58/` gồm context/detail sheets, draw-audit.mjs, browser.json, tracking-*.png, manifest/snapshots. Không sửa code runtime/frontend, không chạy lại CV/identity hoặc gọiLLM; không commit/push. Hai server tiếp tục chạy.
- Giới hạn: đây là correction cóảnh choPHA24,khôngcoi làbenchmarksegmentation mọi pha/video. RerunBVR thửnghiệmkhôngcải thiệnfastserve11964–11968 nênkhôngwritekếtquảno-op;điểmthiếubằngchứngvẫnẩn,khôngvẽvịtrífit. Bản sửa đườngbóng loại đúng đoạntrả/chờ bịcoilàpha vàgiữ head cóảnhđo,khôngclaim đođượcmọiframe.

- StagePASS26pha:11940–12090(ball/player12078) và12315–12588(ball/player12576).24rangeskhác/correctionPHA2/3/readinesssiblingIDsgiữnguyên;heatmapchỉ11940–12078 và12315–12576.454→420contacts,417IDsgiữlại(17đổisangchildrallymới),eventsngoàisourcecũgiữnguyên;8tips/report/summary/exportlocallàmới,khôngCV/LLM.
- Overlay/identity/profile/reference bytesamev15,refinehash/sourcevideostat và9clipkhác giữ nguyên.73pytestcontract/publication/heatmap/trajectory PASS,5nodefixtures và6casecliprendererPASS:oldreturn11863bịloại,newserve11959headđúng601.72/817.59,khôngvẽfootglitch11956/gap/tail. Không đổi runtimecode/frontend nênkhôngbuild/restart. Đãreviewscript/staged data,đangpublishatomic vàbrowser.

- Đãđọc lại plan/reviewcode trướctriểnkhai vàchốt PLAN_READY→IN_PROGRESS. Khôngsửacode runtime;stage datareview vàderived guarded với3khoảngloại[11848,11939],[12091,12314],[12589,12774]. Snapshot rollback gốc hiện tại v15;toàn bộoverlay/IDs/ball_visual phải bytesame.

- BUG-0067/0068 CLOSED sau VERIFIED,2026-12-07.
- Chốt sauvisual-audit:rerunBVR khôngthêm điểm11964–11968 đãđượcchứngminh,nênkhôngwriteball_visual chỉđểđổi segmentID. Giữtoànbộoverlayv15/rawball. Sửađườngbóngđầu bằngreviewcắt11848–11939 làtrảball/chờgiao,vàballFrameBounds mới khôngchohistoriesbắcqua prefix/gap;11955/56 nearP3foot làuncertain khôngđủcoarse support sẽkhôngvẽ. Khôngclaim lấp mọiframefastserve;khungthiếu bằngchứng vẫnẩn. Dùngcơchếreview/publishhiệncó,không cầncode runtime mới;testscontract/browservàảnhsource xácminh.
