import os
import redis.asyncio as redis
from unittest.mock import patch
import service_team_tools_test as fixtures
from agentscope.app import _bus_ops as ops
from agentscope.app.message_bus import MessageBusKeys as K

class HandoffTrace(fixtures.TestTeamSay):
    async def asyncSetUp(self):
        db = ['idle','active','resend','wake','broadcast','finish','release'].index(self._testMethodName[5:])
        def connect(**kw):
            return redis.Redis(unix_socket_path=os.environ['REDIS_SOCKET'], db=db, **kw)
        with patch.object(fixtures.fakeredis.aioredis, 'FakeRedis', connect):
            await super().asyncSetUp()
        self.tool=fixtures.TeamSay(storage=self.storage, message_bus=self.bus,
            workspace_manager=self.workspace_manager, user_id=self.user_id,
            session_id=self.leader_session.id, agent_id=self.leader_agent.id, role="leader")
        self.aid=self.worker_ids[0]
        self.sid=self.worker_sessions[self.aid]
        self.to=(await self.storage.get_agent(self.user_id,self.aid)).data.name

    async def snapshot(self, label, expected):
        sizes = [len(await self.bus.queue_read(K.inbox(s))) for s in self.worker_sessions.values()]
        wakes = len(await self.bus.queue_read(K.wakeup_queue()))
        print("TRACE",label,"inboxes",sizes,"wakes",wakes,flush=True)
        self.assertEqual(sizes+[wakes],expected)

    async def send(self):
        return await self.tool(content="hi w1",to=self.to)

    async def test_idle(self):
        await self.send()
        await self.snapshot('idle',[1,0,1])

    async def test_active(self):
        await ops.register_inbox_consumer(self.bus,self.sid)
        await self.send()
        await self.snapshot('active',[1,0,0])

    async def pause(self):
        with patch.object(ops,'enqueue_run_trigger',side_effect=RuntimeError('test pause')):
            result=await self.send()
        self.assertEqual(result.state,fixtures.ToolResultState.ERROR)
        await self.snapshot('before-wake',[1,0,0])

    async def test_resend(self):
        await self.pause()
        await self.send()
        await self.snapshot('resend',[2,0,1])

    async def test_wake(self):
        await self.pause()
        await ops.enqueue_run_trigger(self.bus,user_id=self.user_id,session_id=self.sid,agent_id=self.aid)
        await self.snapshot('wake-only',[1,0,1])

    async def test_broadcast(self):
        real=ops.enqueue_run_trigger
        calls=0
        async def second(*args,**kw):
            nonlocal calls
            calls+=1
            if calls==2: raise RuntimeError('pause second wake')
            await real(*args,**kw)
        with patch.object(ops,'enqueue_run_trigger',second):
            result=await self.tool(content="all hands",to=None)
        self.assertEqual(result.state,fixtures.ToolResultState.ERROR)
        await self.snapshot('partial-broadcast',[1,1,1])
        await self.tool(content="all hands",to=None)
        await self.snapshot('repeat-broadcast',[2,2,3])


    async def test_finish(self):
        await ops.register_inbox_consumer(self.bus,self.sid)
        await self.send()
        before = (await self.bus.queue_read(K.inbox(self.sid)))[0]
        again = await ops.has_pending_inbox_or_release(self.bus,self.sid)
        after = (await self.bus.queue_read(K.inbox(self.sid)))[0]
        print('TRACE finish',again,'samePayload',before[1]==after[1],'sameEntry',before[0]==after[0])
        self.assertTrue(again)
        self.assertEqual(before[1],after[1])
        self.assertNotEqual(before[0],after[0])
        await self.snapshot('finish',[1,0,0])

    async def test_release(self):
        await ops.register_inbox_consumer(self.bus,self.sid)
        self.assertFalse(await ops.has_pending_inbox_or_release(self.bus,self.sid))
        await self.send()
        await self.snapshot('release',[1,0,1])
