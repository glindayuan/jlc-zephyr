"""Live JLCEDA / EasyEDA Pro CLI driver for end-to-end .eprj3 -> .enet + DRC synchronization."""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class EdaSyncResult:
    cli_executable: str
    project_path: str
    netlist_path: str
    schematic_components: int
    schematic_overlaps: int
    pcb_drc_state: Optional[str] = None
    pcb_drc_errors: Optional[int] = None
    pcb_ratlines: Optional[int] = None
    session_closed: bool = False
    warnings: List[str] = field(default_factory=list)


def detect_eda_cli(override: Optional[str] = None) -> str:
    """Locate the installed lceda-pro or easyeda-pro CLI binary."""
    if override:
        p = Path(override)
        if p.exists():
            return str(p)
        found = shutil.which(override)
        if found:
            return found
        raise FileNotFoundError(f"Specified EDA CLI not found: {override}")

    for name in ("lceda-pro", "easyeda-pro"):
        found = shutil.which(name)
        if found:
            return found

    linux_candidates = [
        "/opt/apps/lceda-pro/lceda-pro",
        "/opt/lceda-pro/lceda-pro",
        "/opt/easyeda-pro/easyeda-pro",
    ]
    for cand in linux_candidates:
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand

    raise FileNotFoundError(
        "Could not locate lceda-pro or easyeda-pro CLI executable. Install JLCEDA Pro v4.1.70+ or pass --cli."
    )


def _extract_json(stdout: str) -> Dict[str, Any]:
    idx = stdout.find('{"ok"')
    if idx < 0:
        raise RuntimeError(f"EDA CLI did not return JSON envelope: {stdout[:400]}")
    return json.loads(stdout[idx:])


def _run_cli(cli: str, args: List[str], timeout: int = 120) -> Dict[str, Any]:
    proc = subprocess.run(
        [cli, *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    out = proc.stdout or ""
    if '{"ok"' not in out and proc.stderr:
        out = proc.stderr
    data = _extract_json(out)
    if not data.get("ok"):
        err = data.get("error") or {}
        raise RuntimeError(f"EDA CLI error [{err.get('code', 'UNKNOWN')}]: {err.get('message', data)}")
    return data


_SYNC_JS = r"""
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const toB64 = async (blob) => {
  if (!blob) return null;
  return await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1] || '');
    reader.onerror = reject;
    reader.readAsDataURL(blob);
  });
};

const checkPcb = Boolean(__CLI__?.args?.checkPcb);

// Poll until project & schematic tree finish loading
let schematics = [];
for (let i = 0; i < 40; i++) {
  try {
    const info = await eda.dmt_Project.getCurrentProjectInfo();
    schematics = await eda.dmt_Schematic.getAllSchematicsInfo();
    if (info?.uuid && schematics?.length && schematics[0]?.page?.length) break;
  } catch {}
  await sleep(300);
}
if (!schematics?.length || !schematics[0]?.page?.length) {
  throw new Error('Schematic page failed to load in project');
}

const page = schematics[0].page[0];
const schTab = await eda.dmt_EditorControl.openDocument(page.uuid);
if (!schTab || !(await eda.dmt_EditorControl.waitForDocumentReady(schTab, 60000))) {
  throw new Error('Schematic document tab failed to become ready');
}
await eda.dmt_EditorControl.activateDocument(schTab);
await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });

const overlaps = await eda.sch_Document.checkComponentOverlaps();
const netlistFile = await eda.sch_ManufactureData.getNetlistFile('jlc_zephyr_sync', 'JLCEDA');
if (!netlistFile) throw new Error('Failed to export JLCEDA .enet netlist');
const netlistB64 = await toB64(netlistFile);

let pcbDrcState = null;
let pcbDrcErrors = null;
let pcbRatlines = null;

if (checkPcb) {
  const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
  if (pcbs?.length) {
    const pcbTab = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
    if (pcbTab && (await eda.dmt_EditorControl.waitForDocumentReady(pcbTab, 60000))) {
      await eda.dmt_EditorControl.activateDocument(pcbTab);
      await sleep(400);
      const drc = await eda.pcb_Drc.checkDetailed({ includeGroups: false });
      const rat = await eda.pcb_Document.getRatlines();
      pcbDrcState = drc?.state ?? null;
      pcbDrcErrors = drc?.totalCount ?? null;
      pcbRatlines = rat?.total ?? (Array.isArray(rat) ? rat.length : null);
    }
  }
}

return {
  schematicOverlaps: overlaps?.overlaps?.length || 0,
  netlistB64,
  pcbDrcState,
  pcbDrcErrors,
  pcbRatlines,
};
"""


def sync_eprj3(
    project_path: str | Path,
    out_netlist: str | Path,
    *,
    cli_override: Optional[str] = None,
    check_pcb_drc: bool = True,
    timeout: int = 180,
) -> EdaSyncResult:
    """Open an .eprj3 project headlessly via lceda-pro CLI, extract .enet + DRC, and always destroy the session."""
    proj = Path(project_path).resolve()
    if not proj.exists():
        raise FileNotFoundError(f"Project file not found: {proj}")
    out_p = Path(out_netlist).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    cli = detect_eda_cli(cli_override)
    open_res = _run_cli(cli, ["open", "--headless", "true", "--path", str(proj)], timeout=60)
    sid = open_res["value"]["sessionId"]
    session_closed = False

    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
        tf.write(_SYNC_JS)
        script_path = tf.name

    try:
        invoke_res = _run_cli(
            cli,
            [
                "invoke",
                "--session",
                sid,
                "--timeout",
                str(timeout * 1000),
                "--args",
                json.dumps({"checkPcb": check_pcb_drc}),
                "--code-file",
                script_path,
            ],
            timeout=timeout + 20,
        )
        val = invoke_res["value"]
        raw_bytes = base64.b64decode(val["netlistB64"])
        out_p.write_bytes(raw_bytes)
        netlist_json = json.loads(raw_bytes.decode("utf-8"))
        comp_count = len(netlist_json.get("components", {}))
    finally:
        try:
            os.unlink(script_path)
        except OSError:
            pass
        try:
            _run_cli(cli, ["session", "close", "--session", sid, "--destroy"], timeout=30)
            session_closed = True
        except Exception:
            session_closed = False

    return EdaSyncResult(
        cli_executable=cli,
        project_path=str(proj),
        netlist_path=str(out_p),
        schematic_components=comp_count,
        schematic_overlaps=int(val.get("schematicOverlaps", 0)),
        pcb_drc_state=val.get("pcbDrcState"),
        pcb_drc_errors=val.get("pcbDrcErrors"),
        pcb_ratlines=val.get("pcbRatlines"),
        session_closed=session_closed,
    )
