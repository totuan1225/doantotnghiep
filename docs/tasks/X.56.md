# X.56 — Giữ P1/P2 theo đúng người khi đổi sân ở videopick7

Trạng thái: `DONE`, 2026-12-07.

## Phân tích

- Người dùng báo frame7922/PHA15:đội có P1 áo đỏ vàP2 áo trắng đã sang sân xa nhưng hiển thị P3/P4;đội đối diện ở sân gần lại nhận P1/P2. Yêu cầu ID gắn với người,không gắn với near/far.
- Clip videopick7 có automatic profile ready,reference_frame1920,không có owner confirmation. Đường chạy dùng ConfirmedIdentityTracker cho profile tự động. Stored overlay đã gán sai group ởframe7922;renderer chỉđọc num/id,không đánh số theo vị trí.
- Codehiện tại chỉđổi orientation khi đủhai đội,marginappearance>.12 và3frame liên tiếp;đang audit nguyênnhân. Có các task lịch sử X.22/X.23 cho identity;task này scoped đến ca đổi sân videopick7,không đóng thay các ca lịch sử chưa nghiệm thu.
- 25range vàcorrectionpha2/pha3 phải giữ nguyên. Bảo toàn frontend vòng/nhãn nhỏP1–P4,video/ball/court và9clip khác. Không mượn code/model/dữ liệu repo thamchiếu;không có đường dẫn pickleball-unified.

## Kế hoạch

### Chốt trước code

- Auditảnh cho thấy đổi sân giữa6500 và7264,độiP1/P2 ởsânxa xuyên phần sau clip. Reference1920 đúngP1 áođỏ/P2 áo trắng. Chi phíappearance ởframe7922:orientationcũ0,5004,đãđổi0,4206,chênh0,0799<threshold0,12. Ba áo trắng làm trungbình cảroster không đủmargin nên mappingnear_group không đổi. Dữliệuảnh có bằngchứngP1 áođỏ ởsânxa,không thểsửa bằngđánh sốnear/far trongfrontend.
- Sample363frame đủroster trước7000 không có opposite witness theo điều kiện đềxuất;134/307samples đủroster sau7200 có opposite witness. Đây làdiagnostic sample,không phảiGTbenchmark toànclip. Tiếp tục audit từngframe ởđầu đổi sân vàstaging.
- Giữ đườngswitch cũ khi globalmargin>.12. Thêm đườngthận trọng cho margin>.02:đủhai đội,oppositecost<=MAX_APPEARANCE_DISTANCE,có người match duy nhất với immutableprofile (best<=.50,gap>=APPEARANCE_MARGIN),mọi witness đồngthuận oppositeorientation,không cóvote mâu thuẫn;đòi hỏi khoảng8frame liên tiếp ở30fps thay3. Giữpause attribution trongprobe vàreset continuity khi xácnhận,không đổi roster IDs/reference/samples gốc.
- File dựkiến:cv/confirmed_identity.py vàtests;identity_repair.py tăng algorithm revision vàgiữcontact_id cho cùng(rally_id,frame,player_id) trong rebuild đểtránh làm mấtliênkết sựkiện không đổi. Testngưỡngthấp cówitness/khôngwitness/incomplete/transient vàswitchback,giữcácguardcũ.
- Sautests, dùngstage_existing với automaticreference bấtbiến,không GPU inference/không tạo owner confirmation;đối chiếuảnh/reference vàbbox saure-ID. Giữ25ranges/correctionPHA2/3,rawball/world/evt,H/video;contacts/coachinglocal/summary/export tínhlại theoID. Publish scoped khi bằngchứngđạt,fingerprint9clip khác nguyêntrạng. Nếu cònmơhồ thìẩnID,không épđủ4nhãn.

1. Audit hình/reference vàdata trước/trong/sauđổi sân,đo orientationcost vàlần gán sai đầu tiên;chốt sửa trước code.
2. Sửa helper identity phù hợp bằng chứng,test đổi sân với profile tươngtự/thiếungười/không đổi sân;giữ roster gốc vàabstain khi không đủbằngchứng.
3. Stage identity từpose/reference lưu sẵn,không tạo owner confirmation;dựng lại contacts/coachinglocal/summary/export,giữ25ranges vànhận xét đúng ID. Snapshot/fingerprint vàreview ảnh trướcpublishscoped.
4. Browser/API xác minh P1 áo đỏ/P2 đúng người ởsânđối diện,đủgiới hạn hồi quy;test phù hợp,reviewdiff vàghi bằngchứng.

| Tiêu chí | Kiểm tra |
| --- | --- |
| P1/P2 giữđúngngười qua đổi sân | Ảnhreference/frame7922 vànhiều frame trước/sau |
| Không gán trùng/nhảy team do frame mơhồ | Tracker tests vàaudit dữliệu |
| Contacts/coaching/heatmap theoID sửa | Staging/API/browser |
| Giữ25ranges và9clip khác | Fingerprints/range compare |

- Rollback scoped từsnapshot. Không thay toànDB;chưa ghi dữliệu runtime trong ANALYZING.

## Nhật ký triển khai

- ĐọcAGENTS,X.23,tracker,stage/publish vàprofile/data chỉđọc. Lưuđiều tra/ảnhignored data/debug/x56/.
- Đọc lại planchốt vàcode trước sửa, lưu baseline4files,PLAN_READY→IN_PROGRESS. Audit tuần tự bổsung cówitnessopposite liên tiếp từframe7238;sample trướcđổi sân không cówitnessopposite theo điều kiện mới. Giữ toàn bộ cảnh báo mơhồ/guardcũ,không đổi frontend.
- 42test identity/publication và108test hồi quy PASS;5nodefixtures PASS. Stagingv11 có12.282frame,đổiđúngorientation7247;frame7922 đủ4người đúng ID,nhưng audit toànclip phát hiện strongpathcũ đảo ngược11903–12008. GhiBUG-0064 trước sửa,giữlive nguyênbản;không coi đúng1frame lànghiệmthu.
- Bổsung kếhoạch trước code tiếp:đối chiếu ảnh/distance118xx–120xx vàthêm veto từbody liên tục ởđúngnửa sân (bbox rõ,khôngocclusion,last_visual_frame mới) cho cảstrong/weakpath;không dùng riêngtrack_id. Mỗi witness vẫn suyorientation từgroupbấtbiến vàteamcamera hiện tại nên đổi sân thật qua net cóthểđổi theo. Đòi hỏi appearance witness đồngthuận với continuity,abstain khi mâu thuẫn;testguard vàstagev12 mới riêngkhông ghiđèstagingv11.

## Bug

- Diagnostic v13 tái hiện false reverse sớm hơn ở11901: ba frame vote đồng thuận vẫn chưa đủ vì distinctive reference xuất hiện lại11903. Trước code tiếp theo, bổ sung hysteresis theo thời gian nguồn: nhớ witness reference của orientation đang ổn định trong0,5s, reset ởwindowgap; opposite proposal trong thời gian này phải abstain và chưa được lật orientation. Không dùng nhãn suy ra làm witness. Chạy nhanh vùng đổi sân/cuối clip, rồi replay toàn bộ trước fullstage v14.

- Điều chỉnh kế hoạch trước vòng tiếp theo: body veto đơn thuần có thể giữ nhầm nhóm khi bắt đầu window ngay sau đổi sân, vì nhãn tạm vẫn dựa orientation cũ. Dừng replay v12 chưa publish. Dùng phiếu reference toàn roster cho cả strong/weak path, không coi nhãn vừa suy ra theo nhóm là bằng chứng độc lập; giữ kiểm tra đủ người, margin và streak. Chạy diagnostic identity-only không MIL trước full stage để rà soát transitions nhanh, rồi full stage riêng có đủ visual/derived. Các ca synthetic phải kiểm tra reference mâu thuẫn trên strong path và không cấm đổi sân thật.

- BUG-0063 và BUG-0064: VERIFIED rồi CLOSED sau review v14.

## Tự review và bằng chứng

- Fullstage v14 PASS:12.282frame,41.027 nhãn/4.590unknown,0duplicate;orientation đo từ nhãn chỉ4→group0 và7247→group1,không đảo ngược cuốiclip. Mọi nhãn trong25playerSpans đúng nhóm vật lý trước/sau đổi sân. Frame7922 và12000 đủP1/P2far,P3/P4near.417contacts,203ID không đổi giữ lại,8tips có đúng người ởframe đo (spike tip làID tổng hợp,không phải contact_events row).
- Ranges/refine hash/rawball hash/readiness/authority/video stat và9clip khác nguyên trạng. Heatmap sau7264 có đủ4physicalIDs vàphân bố chủđạo P1/P2far,P3/P4near. Tất cả assertions nằmignored audit-publish.py vàrepair-v14/reviewed.json. Revision4f57d6ccc4d99100,staged fingerprintbdcd760c3ffcd3a2b9e83d6e6db6363fbb14021e3257fd7642da13b4685ca1a4.
- Đã đọc toàn bộ incremental diff4files vàdocs;46tracker/repair,108hồi quy cuối,27contacts/profile PASS;5frontendfixtures đãPASS,frontendkhôngđổi. Backend idle0jobs được khởi động lại,v14đãnạp;10clipfingerprints giữ nguyên sau restart.
- Publish scoped atomic/fingerprint PASS;kiểm lại liveDB có đúngstaged fingerprint,mọi invariant/ranges/authority/9clip còn lại vẫn đạt. Browser thật5173/API8420 PASS tại1605/7922/11903/12000:revision4f57d6ccc4d99100,25pha,nhãnP1 trên áođỏ trước/sau đổi sân,P2 cùng đội ởsânđối diện;P3/P4 ởđội còn lại. Canvas sourceFrame đúngframeđích,vòng chân/nhãnnhỏ giữ nguyên;visual tracking display-only bù một sốframe thiếupose vàkhông được đếm nhưphépđo. Ảnhlive-*.png vàbrowser.json lưuignored data/debug/x56/;đãxem7922/12000.

- Diagnostic7000–8600 đổi duy nhất7245 sangnear_group1,11600–13286 giữnear_group1. Fullstage có temporal reconciliation lấpđúngbackwardframes vàorientation từstored labels đổi7247. Các bảnstaging thử v11/v12/v13 không được publish.
- Review incremental diff so với4baseline ignored: chỉorientation guard/streak/memory,repairversion/retainedcontactIDs vàregressiontests. Không sửa renderer,pose/model,bóng hoặc ranhgiới pha. Pyflakes không có trongvenv;pytest import/execution đãqua,mục này không được coi là lintPASS.
- Rollback chuẩn bị tại ignored data/debug/x56/repair-v14/rollback.py: dùngpublish scoped vềbefore.db,expectedfingerprint làstaged_fingerprint;không ghi đè thay đổi saupublish vàkhông thayDBtoànbộ.

## Kết thúc

- Đạt các tiêu chí của ca đổi sân videopick7,không còn bug mở thuộcX.56. Mã xử lý có hiệu lực cho lần phân tích tiếp theo vàclip hiện tại đãđược sửa;người dùng chỉ cần tải lại trang,không phảichạy lại phân tích. Hai server tiếp tục chạy,không commit/push.
- Giới hạn: frame mơhồ vẫn có thể thiếu nhãn/pose;không ép4ID vàkhông tuyên bố mọi cá nhân ởmọi frame được benchmarkGT. Task không đóng BUG-0015/X.23 hoặc các ca identity lịch sử khác chưanghiệmthu.
