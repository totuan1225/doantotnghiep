# X.57 — Giữ đúng từng cá nhân P3/P4 qua đổi sân

Trạng thái: `DONE`, 2026-12-07.

## Phân tích

- Người dùng chỉ rõ P4 ban đầu áo trắng sọc đỏ, giày đen; sang sân gần bị gọi P3. P3 ban đầu áo trắng trơn, giày sáng. X.56 giữ đúng nhóm P1/P2 và P3/P4 qua hai sân nhưng chưa xác minh đầy đủ thứ tự từng người trong đội trắng.
- Clip videopick7, automatic reference1920; giữ authority này, P1/P2 đã sửa, 25ranges/correctionPHA2/3, dữ liệu bóng/video/court và9clip khác. Không sửa renderer để đảo tên theo vị trí.
- Theo dõi BUG-0065. Không dùng code/model/dữ liệu repo bên cạnh; task lõi ngoài danh sách tích hợp, không có đường dẫn pickleball-unified.

## Kế hoạch phân tích

1. Audit ảnh người thật ởreference vànhiều frame trước/sau đổi sân, crop áo/quần/giày vàchi phí giữaP3/P4. Xác định lỗi feature, phépghép hoặc drift của learned samples; lưu baseline trước code.
2. Chốt giải pháp vàtiêu chí trước code: physicalP4 phải là áo sọcđỏ/giàyđen ởcảhai sân; P3 áo trơn/giày sáng; kiểmtra P1/P2 vàkhông ép ID ởframe mơhồ. Chạy diagnostic identity-only trước full repair để tránh replay MIL tốn thời gian khi thuật toán chưa đạt.
3. Stage cósnapshot/fingerprint từpose/reference lưu sẵn; dựng lại contacts/coaching/summary/export/heatmap, giữ25ranges/9clip khác. Review cá nhân qua ảnh thật trước publish atomic. Rollback scoped nếu cần.
4. Tests tracker/repair/hồi quy phù hợp, browser sourceFrame/labels/ảnh trước vàsau. Chỉ DONE khi bảnđangphát đã sửa vàkhông còn bug thuộc task.

## Tiêu chí nghiệm thu

- P4 áo trắng sọc đỏ/giày đen vàP3 áo trơn/giày sáng giữ ID ởnhiều frame trước/sau, không chỉ đúng nhóm đội.
- P1 áo đỏ/P2 giữ ID; mơhồ thì abstain, không gán trùng.
- 25ranges/rawball/video/referenceauthority/9clip khác nguyên trạng; derived theoID đã sửa.

## Nhật ký

- Đã xem thủ công4contactsheet quarters-0..3 của36frame (3mốc/pha14–25):72body,68ID đúng và4unknown,0IDhoánđổi. P4 panelđỏ/giàytối vàP3viềnvai/giàysáng được đối chiếu bằngảnh,khôngchỉđội. Gộp18bodyreview trước/sau thành90correspondences độc lập vớioutputID đểasserttrênstaged/live. Thêm76testcore+115hồi quy PASS,bao gồmrestoremedia/calibration/ball/frame mismatch, live prefilter khôngcấp membership, cachekhôngdoublecount,neutralpose/brightness/legacy descriptors.

- Đọc lại kế hoạch/code trước sửa;baseline3files đãlưuignored. PLAN_READY→IN_PROGRESS. Bổsung2feature độc lập vớiqualitygate/croppedfoot/noankle;trọng số55%legacy,15%fullshirt,30%footwear,chuẩn hóa phầnfeature có dữliệu. Chưa sửa runtime.

- Audit nguồn1920/1605/6500/7264/7500/7922/8500/10000/12000/12500 xácnhận P4 giàyđen/sọcđỏ, P3 giàytrắng/viềnvai tối. Frame7500/7922 P4 bịgánP3;12000 lại đúng, nên không được đảo toàn bộ nửa clip. Distances7922 gần bằng0,5332/0,5335 trênP4 thật;ngườiP3 thật lại gầnreferenceP4 hơn0,3480 soP3 0,4057. Đây làfeature alias giữaview trước/sau,không phải renderer.
- Chốt trước code: bổ sung descriptor toàn bề ngang áo (giữcảpanelbênhông) và histogram sáng/tối vùng giày cuối bbox,giữ descriptor torso/quần cũ. Ghép trọng số có giới hạn,feature thiếu thì không tạo bằngchứng;khônghardcodeP4/đỏ/near/far hoặcđảoID bằngngưỡngthời gian. Reference bấtbiến vàjointassignment/continuity/abstain vẫn giữ. Thử diagnostic gồm crop vàscores,giữv14orientation;chỉ fullstage sau khi các mốc cá nhân đạt. Nếu feature vẫn mơhồ,ưu tiênkhônggán hơn làép tên.
- Files dựkiến:cv/confirmed_identity.py vàtests;identity_repair.py tăngrevision khi chốt;docs spec/decision/tracking. Không đổi schema/API/frontend. Test hai áo trắng cùngmàutrungtâm nhưngkhácgiày/panel,missingfootcrop,giữcompatdescriptorcũ vàfalse-end-switch guards. Rủiro:giày bịche/bóngđổ/boxcắt chân;feature phải cóqualitygate vàkhông học từIDsuyra mơhồ.

- Đã đọc AGENTS vàX.56;X.56 chỉ chứng minh invariant nhóm, ảnh mới chứng minh lỗi cá nhân còn tồn tại. Chưa thay code/runtime.

## Bug và review

- Publish atomic/fingerprint vàkiểmtralại live PASS:sourcebdcd760c…→staged789a9620…,9clip còn lại giữ nguyên. Backend idle được restart đểnạpcodev15,server8420/frontend5173 tiếp tục chạy. Rollback guarded từrepair/before.db quaignored repair/rollback.py;không ghi đè dữliệu thay đổi saupublish.
- Chrome/API live6frame1605/7500/7922/11903/12000/12500 PASS:revision575a9149a1d90d4d,25tiles/cutoffs,sourceFrame/seek/label theoIDmới. Đãxemảnh1605 trướcđổisân và7922 sauđổi sân:panelđỏ/giàytối đúngP4,viềnvai/giàysáng đúngP3,P1/P2đúngngười.12000P4mơhồ nênẩnnhãn,khônggánP3. Ảnhnative tracking-*.png/root live-*.png vàbrowser.json lưuignored data/debug/x57/.
- VERIFIED→CLOSED BUG-0065/0066 sauđối chiếuảnh,tests,staged/live vàreviewdiff. Không cònbugmởthuộctask;khôngcommit/push. Chỉ nghiệmthu các ca/ảnh/contract đãkiểm tra,khôngkhẳngđịnh100%identityGT mọi frame/video. Khôngcócode đảoP3/P4 theo timestamp/near/far,khôngsửaoriginalreference thànhownerconfirmation.

- Fullstage v15 PASS:12.282frame,45.176labelled/738unknown,0duplicate. Orientationstored2→group0,7247→group1,khôngfalse reverse.90bodyảnhmanualGT được soIoU trênstaged:86IDđúng/4unknown/0hoánđổi.454contacts/354IDsgiữlại,8tips liên kết đúng measurement;heatmap4ID đúngnhómsauđổi sân.25ranges/correctionPHA2/3/readiness/refine/rawball/video/referenceauthority và9clip khác giữ nguyên. Revision575a9149a1d90d4d,staged fingerprint789a962004680a49a6a2a710e2b908efa7580955b0d0cea871a676dcbc44f163.
- Đã review incremental7filescode/tests vàdocs;76core+115hồi quy PASS,diffcheckđạt. Browser đãđạt nhưbằngchứng trên;khôngđổi frontend nênkhôngbuildlại.

- Full diagnostic từposebackup PASS:orientation7245 duy nhất,7500/7922/8500/10000/11903/12500 đúng từngP3/P4;12000P4tạmunknown,P3vẫnđúng,khôngépđủnhãn.76test cuốiPASS. Trướcreplayfull,bổsung giữpose neutral trongorientationprobe (participantTrue nhưng khôngID cho cácquan sát đãđược admission) đểlầnxửlýsaunữa khônglại làm mấtbody;test preparedprobe phảigiữbbox/unknown. Không biếnunknownthànhphépđo cá nhân. Đãvalidate backup/live cócùngvideo/calibration/frame/ball,digestpose a08e96621d1e09881db07d803e2fef354e70614d1735f9f65fa614fe5780b8ee.

- Audit rawlive cho thấy nhiều frame7238–7246 đãmấtpose trongv14abstain vàcácframe7247+ thiếu đủhaiđội;ngaycảobserve-before-filter không thể táitạo cơthể đãmất. Bản snapshot trướcX.56 cònrawobservations đầyđủ,cùngvideo/court/ball/frame và25labels. Chốt trước code:thêm offline observation_snapshot_path đểkhôi phục pose gốc trongstaging;validatevideos/calibrations/framekeys/rawball khớp trướcghi,không đổi authority/labels vàkhôngchạyYOLO. Re-ID,visual/contacts/report vẫn dựng mới. Thêmtest cachemismatch bịtừchối vàreplay cơthể cótrongbackup màlive đãmất. Diagnostic trướcfullstage phải dùngcùngnguồnpose gốcđãkiểmchứng. Files identity_repair.py/pass2.py vàtestrepair bổsung;khôngcóAPIpublic mới.

- Diagnostic HS+legacyorientation đãđúng cá nhân7500/7922/8500/10000/12500 nhưng orientation vẫn muộn7354:lọc is_candidate trướcorientation bịphụthuộc nhãn tạm mới nên bỏ mất1người tại724x. Trước code tiếp,bổsung bước observe_orientation từroster hình học/pose hợp lệ trước membershipfilter,cache1lần/sourceframe đểkhôngđếm đôi streak. Dùngcảlive PoseTracker vàstored repair;giữ lọc spectator/membership lúcgánID,khôngpromote rawbody thànhparticipant. Filebổsung players.py/pass2.py vàtests;trắcnghiệm chuẩn bị/assign cùngframe không doublecount,roster lọc không ngănflip thật. Đây làphầncòn lại BUG-0066,không thayngưỡngv14.

- BUG-0065 vàBUG-0066 CLOSED sauVERIFIED,2026-12-07.
- BUG-0066 từtest/dryrun trướcpublish:HSVvaluebin gây lỗiánh sáng vàorientationmới chậm tới7366. Chốt thayHSfullshirt vàgiữlegacyteamorientation riêng,trước code tiếp. Không sửa ngưỡngorientation đãnghiệmthu;không sửa test đểchấpnhận mấtID.
