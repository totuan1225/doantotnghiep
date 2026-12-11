"""Keep padding from joining independent, serve-validated refine records."""
import math


def terminal_frame(record, start, end):
    diag = record.get('diagnostics') or {}
    evidence = diag.get('phase_terminal') or {}
    frame = evidence.get('frame')
    if (diag.get('phase_policy_version') == 2 and evidence.get('version') == 1
            and evidence.get('source') == 'image_net_fault_v1'
            and type(frame) is int and start <= frame <= end):
        return frame
    return end


def adjust_record_spans(record, spans, fps):
    """Retain an observed serve and stop overlays at a confirmed terminal.

    Legacy artifacts and manual/reviewed ranges keep their existing contract.
    A plane projection can put an airborne serve outside the court and make
    active-play trimming start after the actual contact.
    """
    diag = record.get('diagnostics') or {}
    if diag.get('phase_policy_version') != 2:
        return spans
    anchor = diag.get('phase_anchor_start_frame')
    result = []
    for start, end, ball_end in spans:
        if (type(anchor) is int and record['refined_start_frame'] <= anchor < start
                and start - anchor <= 2 * fps and anchor <= end):
            start = anchor
        result.append((start, end, min(ball_end, terminal_frame(record, start, end))))
    return result


def record_frame_limits(records, fps, drawn_ids=()):
    limits={}
    groups={}
    for i,r in enumerate(records):
        if r.get('verdict')!='rally' or r.get('refined_start_frame') is None or r.get('refined_end_frame') is None:
            continue
        start=int(r['refined_start_frame']);end=int(r['refined_end_frame'])
        start=max(start,int(r.get('pass1_start_frame',start)))
        if end<=start:start=int(r['refined_start_frame'])
        limits[i]=(start,end)
        wid=r.get('pass1_window_id')
        if wid is not None and wid not in drawn_ids:groups.setdefault(wid,[]).append(i)
    safe_fps=float(fps) if fps and fps>0 else 30.
    for indices in groups.values():
        indices.sort(key=lambda i:limits[i][0])
        for left,right in zip(indices,indices[1:]):
            start,end=limits[left];next_start,_=limits[right]
            if not start<next_start<=end or end-next_start>2*safe_fps:
                continue
            diag=records[right].get('diagnostics') or {}
            components=diag.get('serve_gate_components') or {}
            anchor=diag.get('anchor_t')
            raw_before=(records[left].get('diagnostics') or {}).get('raw_segment')
            if (diag.get('anchor_source')!='serve_contact' or not isinstance(anchor,(int,float))
                    or not math.isfinite(anchor) or not isinstance(raw_before,(list,tuple)) or len(raw_before)!=2):
                continue
            # The new serve must follow the preceding classifier segment,
            # rather than be a contact inside an ongoing exchange.
            if raw_before[1]>next_start/safe_fps or not next_start/safe_fps<=anchor<=(next_start/safe_fps)+1:
                continue
            if ((components.get('pre_serve') or 0)<.55 or (components.get('contact') or 0)<.3
                    or not ((components.get('flight') or 0)>=1 or (components.get('landing') or 0)>0)):
                continue
            limits[left]=(start,next_start-1)
    return limits
