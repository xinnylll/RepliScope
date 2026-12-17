import contextlib
import csv
from copy import deepcopy
from io import StringIO
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from scope.record import Record,load,filehash,digest
from scope.execute import assert_locked,run
from scope.benchmark import score,compare
from scope.verify import verify,registered,check_calls
from scope.publication import describe,movements
from scope.pipeline import start_new
from evaluation.baseline import fixed
from evaluation.grade import judge


class Integrity(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'test'
        shutil.copytree("runs/integrated",self.path,ignore=shutil.ignore_patterns("private"))

    def test_no_network_needed(self):
        with patch('urllib.request.urlopen',side_effect=AssertionError('Offline path opened network')):
            with contextlib.redirect_stdout(StringIO()):
                self.assertEqual(verify(self.path),Record(self.path).head)

    def test_terminal_truncation(self):
        log=self.path/'events.jsonl'
        log.write_bytes(b''.join(log.read_bytes().splitlines(keepends=True)[:-1]))
        with self.assertRaises(ValueError):verify(self.path)

    def test_forged_response(self):
        p=self.path/'responses'/'02.json'
        p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaises(ValueError):registered(Record(self.path))

    def test_forged_request(self):
        (self.path/'private').mkdir()
        (self.path/'private'/'01.json').write_bytes(b'{}')
        with self.assertRaises(ValueError):check_calls(Record(self.path))

    def test_wrong_head(self):
        with self.assertRaises(ValueError):registered(Record(self.path),"0"*64)

    def test_changed_expression(self):
        path=self.path/'lock.json'
        path.write_bytes(path.read_bytes().replace(b'"expr": "',b'"expr": "0 + ',1))
        with self.assertRaises(ValueError):assert_locked(Record(self.path))

    def test_no_second_execution(self):
        with self.assertRaises(ValueError):run(Record(self.path),None)
        with self.assertRaises(FileExistsError):Record(self.path,create=True)

    def test_no_oracle_before_computation(self):
        r=Record(self.path)
        events=[]
        for e in r.events:
            if e['action']=='execute':break
            events.append(e)
        r.events=events
        with patch('scope.benchmark.targets',side_effect=AssertionError('Early benchmark access')):
            with self.assertRaisesRegex(ValueError,'Estimates required'):score(r,None)

    def test_parent_needs_reason(self):
        with self.assertRaises(ValueError):start_new('unused',None,'topic',parent=self.path)

    def test_evidence_detached_from_credentials(self):
        when=Record(self.path)
        calls,answers,private=check_calls(when)
        self.assertFalse(private)
        self.assertEqual(len(calls),len(answers))
        before=[e for e in when.events if e["action"]=="send" and e["label"] in ("select","audit")]
        for e in before:
            self.assertTrue(set(e["fields"])<=set(("task","materials","catalog","opened","format_feedback")))


class Controls(unittest.TestCase):
    def test_rule_arm_reads_active_code(self):
        lines=['X=[]','b={}','for count,x in X:', '    if 2 <= count <= 6:',
               '        b[count].append(x)','dead=np.min([0])',
               'tx,ty=np.array(sorted([(n, np.max(v)) for n,v in b.items()])).T','ax.plot(tx,ty)']
        docs={'article':{'P91':'minimum citation count'},
              'implementation':{f'C21L{i:02d}':s for i,s in enumerate(lines,1)},
              'records':{'fields_in_order':['teamsize','impact'],'columns':{'impact':{'low':1}}}}
        answer,plan=fixed(docs)
        self.assertEqual(answer['findings'][0]['status'],'conflict')
        self.assertEqual(plan['series'][0]['expr'],'np.max(impact)')
        docs['implementation']['C21L07']=docs['implementation']['C21L07'].replace('max','min')
        self.assertEqual(fixed(docs)[0]['findings'][0]['status'],'agrees')

    def test_wrong_line_cannot_score(self):
        case={"different":True,"anchor":["a","b"]}
        result={'findings':[{'evidence':['a','c'],'status':'conflict'}]}
        self.assertFalse(judge(result,case)['exact'])
        result["findings"][0]["evidence"]=['b','a']
        self.assertTrue(judge(result,case)['exact'])
        result["findings"].append(deepcopy(result["findings"][0]))
        self.assertFalse(judge(result,case)['exact'])

    def test_no_silent_win(self):
        case={"different":False,"anchor":["a","b"]}
        self.assertFalse(judge({},case)['exact'])
        result={'findings':[{'evidence':['a','c'],'status':'unclear'}]}
        self.assertTrue(judge(result,case)['exact'])
        self.assertFalse(judge(result,case)['strict'])

    def test_narrative_reversal_from_rows(self):
        data=[dict(team=i+1,estimate=x) for i,x in enumerate([1,4,3,5])]
        self.assertEqual([m['direction'] for m in movements(data)],['up','down','up'])
        self.assertIn('dip between teams of 2 and 3',describe("Series",data))
        data[2]['estimate']=4.5
        self.assertIn('no reversals',describe("Series",data))

    def test_duplicate_points_fail(self):
        p=dict(id="a",team=1,role="primary",metric="m",estimate=0.5)
        with self.assertRaises(ValueError):compare([p,p],{1:{"m":0.2}})


if __name__=="__main__":unittest.main()

