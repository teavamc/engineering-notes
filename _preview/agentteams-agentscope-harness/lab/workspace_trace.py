"""Only the provider API is doubled. No remote sandbox or model."""
import asyncio
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, patch
from opensandbox import Sandbox, SandboxManager
from agentscope.workspace._opensandbox._opensandbox_workspace import (
    OpenSandboxWorkspace, METADATA_WORKSPACE_ID_KEY,
)

async def trace(states, expected, error=None):
    ws=OpenSandboxWorkspace(workspace_id="w1")
    manager=AsyncMock()
    infos=[Obj(id=name,created_at=stamp,status=Obj(state=state))
           for stamp,(name,state) in enumerate(states)]
    manager.list_sandbox_infos.return_value=Obj(sandbox_infos=infos)
    handle=AsyncMock()
    handle.is_running.return_value=True
    if error:
        exc=RuntimeError("simulated provider response")
        exc.status_code=error
        handle.renew.side_effect=exc
    trace=[]
    def call(method):
        async def invoke(**kw):
            handle.id=kw.get('sandbox_id','new')
            if method=='create':
                assert kw['metadata'][METADATA_WORKSPACE_ID_KEY]=='w1'
            trace.append((method,handle.id))
            return handle
        return invoke
    with (patch.object(SandboxManager,'create',AsyncMock(return_value=manager)),
          patch.object(Sandbox,'create',call('create')),
          patch.object(Sandbox,'connect',call('connect')),
          patch.object(Sandbox,'resume',call('resume'))):
        try:
            await ws._provision_backend()
            result=ws.sandbox_id
        except RuntimeError as ex:
            if 'disappeared' not in str(ex): raise
            result='aborted'
        assert manager.list_sandbox_infos.call_args.args[0].metadata[METADATA_WORKSPACE_ID_KEY]=='w1'
        actual=(trace,result,handle.renew.await_count,handle.pause.await_count)
        print('TRACE w1',states,'renewError',error,'observed',actual)
        assert actual==expected
        if result!='aborted': await ws._teardown_backend()

async def main():
    running=[('a','Running')]
    both=running+[('b','Paused')]
    await trace(running,([('connect','a')],'a',1,0))
    await trace(both,([('resume','b')],'b',1,0))
    await trace([],([('create','new')],'new',0,0))
    await trace(running,([('connect','a')],'a',1,0),503)
    await trace(running,([('connect','a')],'aborted',1,1),404)

asyncio.run(main())
