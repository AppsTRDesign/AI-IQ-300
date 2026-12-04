"""The process panel names a process by the command as typed, not by the temp script PowerShell runs."""
import asyncio
import sys

from app.process_manager import ProcessManager


def test_label_is_the_typed_command(tmp_path):
    async def go():
        m = ProcessManager()
        info = await m.start([sys.executable, "-c", "print(1)"], str(tmp_path), {}, owner="t",
                             label="  Get-Date;\n  dir   ")
        await asyncio.wait_for(info.done.wait(), 30)
        return info.public()

    pub = asyncio.run(go())
    assert pub["label"] == "Get-Date; dir"
