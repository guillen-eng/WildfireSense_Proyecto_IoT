import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from cloud.app import AlertStore, TOPIC
from cloud.readings import parse_batch
from edge.evidence import EvidenceBuffer, EVIDENCE
from edge.logic import READINGS, SOS, ALERTS
from edge.main import Gateway
from edge.transport import Journal, ACK, SUMMARY, wire
from lab.fleet import fleet

T = 1784073600
V = (8., 16., 22., 60.)


class EvidenceTests(unittest.TestCase):
    def test_pre_post_and_run_isolation(self):
        batches = []
        b = EvidenceBuffer(batches.append)
        for k in range(71):
            b.observe('r', 'node_0001', 'a', k, T+10*k, V)
            b.observe('other', 'node_0001', 'a', k, T+10*k, V)
        b.trigger('r','node_0001',T+700)
        b.trigger('r','node_0001',T+700)
        for k in range(71, 132):
            b.observe('r','node_0001','a',k,T+10*k,V)
        b.flush()
        rows = [r for x in batches for r in x['readings']]
        self.assertEqual([x['seq'] for x in rows], list(range(10,131)))
        self.assertTrue(all(x['run_id']=='r' and x['batch_id']==x['event_id'] for x in batches))
        self.assertEqual(len({x['batch_id'] for x in batches}),len(batches))
        for x in batches:
            parse_batch(wire(x).encode())

    def test_bounds_and_neighbour(self):
        out=[]; b=EvidenceBuffer(out.append,max_nodes=2,history_rows=3,max_active=1,batch_rows=2)
        for n in ('node_0001','node_0002','node_0003'):
            for k in range(5): b.observe('r',n,'a',k,T+k,V)
        self.assertEqual(len(b.history),2)
        self.assertEqual(b.count['evidence_history_evictions'],1)
        self.assertEqual(b.count['evidence_history_overwrites'],6)
        b.trigger('r','node_0002',T+4,'node_0003')
        self.assertEqual(len(b.active),1)
        self.assertEqual(b.count['evidence_capture_evictions'],1)
        self.assertEqual([x['readings'][0]['id'] for x in out],['node_0002','node_0003'])
        b.observe('r','node_0003','x'*65,5,T+5,V)
        self.assertEqual(b.count['evidence_incompatible_readings'],1)

    def test_journal_limit_priority_restart_and_ack(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'e.db'; j=Journal(path)
            self.assertTrue(j.save_evidence({'event_id':'a'},limit=1))
            self.assertFalse(j.save_evidence({'event_id':'b'},limit=1))
            self.assertTrue(j.save(ALERTS,{'event_id':'alarm'}))
            self.assertEqual([x[0] for x in j.pending()],[ALERTS,EVIDENCE])
            j.db.close(); j=Journal(path)
            self.assertEqual(j.backlog(),2)
            j.confirm('a'); j.confirm('a')
            self.assertEqual(j.backlog(),1)
            self.assertTrue(j.save_evidence({'event_id':'b'},limit=1))
            j.db.close()

    def test_gateway_cloud_contract_and_recovery(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'EDGE_DB':str(Path(d)/'edge.db'),'EDGE_EVIDENCE':'1'}):
            gw=Gateway(); cloud=AlertStore(Path(d)/'cloud.db')
            sent=[]
            gw.client.publish=lambda topic,body,qos=0,retain=False: (sent.append((topic,body,qos)) or SimpleNamespace(rc=0))
            def msg(topic, data, qos=0):
                gw.on_message(None,None,SimpleNamespace(topic=topic,payload=wire(data).encode(),qos=qos))
            # Normal traffic must not export any sensor evidence.
            for _,m in fleet(nodes=10, cycles=10, scene='normal', run='normal'):
                msg(READINGS+m['node_id'],m)
            gw.evidence.flush()
            self.assertEqual(gw.count['evidence_batches'],0)
            # Cloud is down: accepted readings, critical alerts and evidence remain in journal.
            for _,m in fleet(nodes=1000,cycles=48,scene='fast_fire',run='fire'):
                msg(SOS if m['type']=='sos' else READINGS+m['node_id'],m,1 if m['type']=='sos' else 0)
            gw.evidence.flush(); gw.flush()
            self.assertEqual(gw.engine.accepted,48081)
            self.assertGreater(gw.count['suspected_fire'],0)
            self.assertEqual(gw.count['sos_alert'],1)
            self.assertGreater(gw.count['evidence_batches'],0)
            self.assertEqual(gw.count['evidence_dropped_batches'],0)
            self.assertFalse(gw.uplink())
            gw.store.db.close(); gw.store=Journal(Path(d)/'edge.db')
            # Replay actual journal payloads through real Cloud ingestion; intentionally repeat
            # evidence once before ACK. No broker or TCP is emulated by these assertions.
            inserted=0; loops=0
            while gw.store.backlog():
                loops+=1; self.assertLess(loops,10)
                for topic,body in gw.store.pending():
                    event=json.loads(body); raw=body.encode()
                    if topic==EVIDENCE:
                        result, ident, added, _=cloud.ingest_readings(raw)
                        self.assertIn(result,('inserted','duplicate')); inserted+=added
                        self.assertEqual(cloud.ingest_readings(raw)[2],0)
                    elif topic==SUMMARY:
                        result,ident=cloud.ingest_summary(raw); self.assertIn(result,('inserted','duplicate'))
                    else:
                        self.assertEqual(topic,TOPIC); self.assertIn(cloud.ingest(topic,raw),('inserted','duplicate')); ident=event['event_id']
                    msg(ACK,{'event_id':ident},1)
            self.assertEqual(gw.store.backlog(),0)
            self.assertGreater(inserted,0)
            self.assertEqual(cloud.stats()['stored_readings'],inserted)
            self.assertEqual(cloud.stats()['total_alerts'],gw.count['environmental_risk']+gw.count['suspected_fire']+1)
            self.assertEqual(cloud.readings(run_id='normal'),[])
            incidents=cloud.incidents()['incidents']
            self.assertTrue(incidents)
            self.assertTrue(all(i['peak_pm25'] is not None for i in incidents))
            from datetime import datetime
            for i in incidents:
                rows = cloud.readings(run_id='fire',node_id=i['first_node'],limit=1000)
                t = datetime.fromisoformat(i['first_seen']).timestamp()*1000
                self.assertTrue(any(r['ts_ms'] < t for r in rows))
                self.assertTrue(any(r['ts_ms'] > t for r in rows))
            self.assertTrue(all(r['run_id']=='fire' for r in cloud.readings(limit=5000)))
            gw.store.db.close()

    def test_decisions_unchanged_when_evidence_enabled(self):
        results=[]
        for enabled in ('0','1'):
            with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'EDGE_DB':str(Path(d)/'e.db'),'EDGE_EVIDENCE':enabled}):
                gw=Gateway(); alerts=[]
                def publish(topic,body,qos=0,retain=False):
                    if topic==ALERTS:
                        event=json.loads(body)
                        alerts.append({k:v for k,v in event.items() if k not in ('rx_ts','generated_at','edge_processing_ms')})
                    return SimpleNamespace(rc=0)
                gw.client.publish=publish
                for _,m in fleet(nodes=49,cycles=48,scene='fast_fire',run='same'):
                    topic=SOS if m['type']=='sos' else READINGS+m['node_id']
                    gw.on_message(None,None,SimpleNamespace(topic=topic,payload=wire(m).encode(),qos=int(topic==SOS)))
                results.append(alerts); gw.store.db.close()
        self.assertTrue(results[0])
        self.assertEqual(results[0],results[1])


if __name__=='__main__': unittest.main()
