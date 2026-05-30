import json
import traceback
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from services.agent import CryptoAnalysisAgent
from services.latex_parser import parse_latex, ExtractedPhase

router = APIRouter()


@router.websocket("/analysis/{session_id}")
async def analysis_ws(websocket: WebSocket, session_id: str):
    await websocket.accept()
    try:
        raw = await websocket.receive_text()
        payload = json.loads(raw)

        # New format: { "latex": "..." }
        latex_input = payload.get("latex", "")

        if latex_input:
            # Parse LaTeX to extract phases
            parse_result = parse_latex(latex_input)
            phases = parse_result.phases

            if not phases:
                await websocket.send_text(json.dumps(
                    {"event": "error", "data": {"message": "未能从 LaTeX 中解析出任何阶段"}},
                    ensure_ascii=False
                ))
                return

            # Send extracted phases to frontend for display
            await websocket.send_text(json.dumps({
                "event": "phases_extracted",
                "data": {
                    "title": parse_result.title,
                    "phases": [
                        {
                            "number": p.number,
                            "name": p.name,
                            "formula_count": len(p.formulas),
                        }
                        for p in phases
                    ],
                },
            }, ensure_ascii=False))
        else:
            # Backward compatibility: old { "phases": { "setup": "...", ... } } format
            phases_dict = payload.get("phases", {})
            if not phases_dict:
                await websocket.send_text(json.dumps(
                    {"event": "error", "data": {"message": "未提供 LaTeX 输入"}},
                    ensure_ascii=False
                ))
                return

            phases = [
                ExtractedPhase(number=i + 1, name=k, content=v, formulas=[])
                for i, (k, v) in enumerate(phases_dict.items())
                if v
            ]

        # Run agent with extracted phases
        agent = CryptoAnalysisAgent(session_id=session_id)
        async for event in agent.run(phases):
            await websocket.send_text(json.dumps(event, ensure_ascii=False))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"[WS ERROR] {e}")
        traceback.print_exc()
        try:
            await websocket.send_text(
                json.dumps({"event": "error", "data": {"message": str(e)}}, ensure_ascii=False)
            )
        except Exception:
            pass
    finally:
        await websocket.close()
