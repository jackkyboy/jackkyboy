import importlib.util
import json
import os
from pathlib import Path
import unittest
from xml.etree import ElementTree
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('gen',ROOT/'scripts/generate_profile.py')
gen=importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
class RenderTests(unittest.TestCase):
    def test_themes(self):
        portrait=json.loads((ROOT/'assets/portrait.json').read_text())
        for theme in ('dark','light'):
            svg=gen.render(theme,portrait,{'repos':5,'stars':3,'followers':1,'commits':1234})
            ElementTree.fromstring(svg)
            self.assertIn('>1,234</text>',svg)
            self.assertIn('stroke="#f5f5f0"',svg)
            self.assertNotIn('<script',svg)
    def test_no_data(self):
        svg=gen.render('dark',{'paths':['M0 0h1']},None)
        self.assertEqual(svg.count('>n/a</text>'),7)
    def test_public_counts(self):
        with patch.object(gen,'get_json',side_effect=[{'followers':2},[{'private':False,'stargazers_count':4},{'private':True,'stargazers_count':99},{'private':False,'stargazers_count':1}]]), patch.dict(os.environ,{'GITHUB_TOKEN':''}):
            self.assertEqual(gen.collect(),{'repos':2,'stars':5,'followers':2})
    def test_activity_filters_private(self):
        c={}
        for group,total in gen.GROUPS:
            c[group]=[{'repository':{'visibility':'PUBLIC'},'contributions':{'totalCount':3}},{'repository':{'visibility':'PRIVATE'},'contributions':{'totalCount':200}}]; c[total]=2
        with patch.dict(os.environ,{'GITHUB_TOKEN':'test'}),patch.object(gen,'get_json',return_value={'data':{'user':{'contributionsCollection':c}}}):
            self.assertEqual(gen.public_activity(),{'commits':3,'activity':12})
            c[gen.GROUPS[0][1]]=101
            self.assertEqual(gen.public_activity(),{'commits':None,'activity':None})
    def test_line_stats(self):
        with patch.object(gen,'get_json',return_value=[{'author':{'login':'JACKKYBOY'},'total':3,'weeks':[{'a':11,'d':4}]}]):
            self.assertEqual(gen.contributor_lines({'name':'test'}),(11,4))
        with patch.object(gen,'get_json',return_value=None):
            self.assertIsNone(gen.contributor_lines({'name':'test'}))
    def test_large_repo_zero_lines(self):
        with patch.object(gen,'get_json',return_value=[{'author':{'login':'jackkyboy'},'total':9,'weeks':[{'a':0,'d':0}]}]):
            self.assertIsNone(gen.contributor_lines({'name':'test'}))
    def test_partial_coverage(self):
        with patch.object(gen,'get_json',side_effect=[{'followers':2},[{'private':False,'name':'a','stargazers_count':1,'size':1},{'private':False,'name':'b','stargazers_count':1,'size':1},{'private':False,'name':'fork','stargazers_count':1,'size':1,'fork':True}]]),patch.object(gen,'public_activity',return_value={}),patch.object(gen,'contributor_lines',side_effect=[(12,3),None]):
            self.assertEqual(gen.collect(lines=True),{'repos':3,'stars':3,'followers':2,'line_coverage':[1,2],'added':12,'deleted':3})
if __name__=='__main__': unittest.main()
