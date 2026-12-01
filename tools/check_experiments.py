#!/usr/bin/env python3
"""Check portable experiment evidence, chronology, links and graph provenance."""
import argparse
import hashlib
import html as H
import json
from pathlib import Path
import re
import urllib.parse as U

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '说明/五类时延分析'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def payload(did):
    return json.loads((ROOT / '网页/data' / (did + '.js')).read_text().split('=', 1)[1].rstrip(';'))


def check_radio_results():
    """Verify the archived radio results and their standalone publication."""
    catalog_text = (ROOT / '网页/catalog.js').read_text()
    catalog = json.loads(catalog_text.split('window.READER_CATALOG=', 1)[1].rstrip(';'))
    docs = {d['id']: d for d in catalog['docs']}
    manifest = {d['topic']: d for d in read(ROOT / '说明/experiments.json')['documents']}
    hub = next(d for d in catalog['docs'] if d.get('topic') == 'research-results-index')
    hub_html = payload(hub['id'])['html']
    expected = {
        'real-usrp-results': ('真实USRP', ['TEST-712', 'TEST-713', 'TEST-714', '93.767']),
        'vrtsim-simulation-results': ('VRTSIM仿真', ['演变过程', '测试结果', 'TEST-715', 'TEST-716', '4.501392', '244', '3,177']),
    }
    hub_links = []
    page_links = {}
    for topic, (title, terms) in expected.items():
        entry = manifest[topic]
        doc = docs[catalog['experimentStages'][topic]]
        assert entry['independentExperiment'] == doc['independentExperiment'] == topic
        assert not any(key in doc for key in ('researchStep', 'stepExperiment', 'parentTopic'))
        assert doc['title'] == title and doc['snapshot'] == entry['source']
        assert doc['sha256'] == sha(ROOT / entry['source'])
        route = '#/doc/' + doc['id']
        html = payload(doc['id'])['html']
        for term in terms:
            assert term in html and term in doc['search'], (title, term)
        assert '#/local' not in html, title
        assert hub_html.count(route) == 1, title
        hub_links.append(hub_html.index(route))
        page_links[route] = html
    assert hub_links == sorted(hub_links)
    for route, html in page_links.items():
        assert any(peer in html for peer in page_links if peer != route)
    print(json.dumps({'status': 'PASS', 'independentResults': list(expected),
                      'hubOrder': True, 'searchableBody': True}, ensure_ascii=False))


def main():
    cat = json.loads((ROOT / '网页/catalog.js').read_text().split('window.READER_CATALOG=', 1)[1].rstrip(';'))
    docs = {d['id']: d for d in cat['docs']}
    manifest = read(ROOT / '说明/experiments.json')['documents']
    plans = [d for d in read(ROOT / '说明/reading-notes.json')['documents'] if d.get('researchStep')]
    step_numbers = sorted(int(p['researchStep'].removeprefix('step-')) for p in plans)
    assert step_numbers == list(range(1, len(plans) + 1)), 'Plan steps must be unique and contiguous'
    assert len(manifest) == len({d['topic'] for d in manifest}), 'Duplicate result topic'
    assert {d['topic'] for d in manifest} == {'tdd', 'scs', 'multi-ue', 'layers', 'tail', 'original-startup-diagnosis', 'source-latency-difference', 'rfsim-startup-sync-design'} | {p['researchStep'] for p in plans} | {f'step-1-experiment-{i}-results' for i in range(1,6)}
    for plan in plans:
        matches = [d for d in manifest if d.get('researchStep') == plan['researchStep']]
        assert len(matches) == 1 and matches[0]['planTopic'] == plan['topic'], plan['source']
    latest = read(ROOT/'说明/研究结果与分析/数据/第一步_槽边界同步修复后_27条件_20261117.json')
    assert latest['status']=='PASS' and latest['unique_runs']==27
    assert latest['complete_transactions']==59400 and latest['statistical_transactions']==54000
    assert latest['original_formal_runs']==0 and latest['actual_NAS']==[{'actual_fiveqi':9,'qfi':9}]
    assert latest['conditions']['sync_at_burst_end']==1 and not latest['conditions']['continuous_tx']
    assert len(latest['groups'])==9 and all(c['complete']==2200 and c['statistical']==2000 for c in latest['cases'])
    def current_group(tool,size,head=None):
        return next(g for g in latest['groups'] if (g['tool'],g['data_bytes'],g['header_bytes'])==(tool,size,head))
    provenance = read(BASE / '数据/来源与图片核验.json')
    for item in provenance['aggregateCopies']:
        assert sha(BASE / item['file']) == item['sha256'], item['file']
    for item in provenance['figures']:
        assert sha(BASE / item['file']) == item['sha256'], item['file']
    # The source report hyperlinks must identify the exact reports read for curation.
    research_prefix = 'oi-wireless-ran-latency-analysis/research/latency-analysis/'
    source_reports = [s for s in provenance['sources'] if s['source'].endswith('.md')]
    for item in source_reports:
        matching = [d for d in docs.values() if research_prefix + item['source'] in d['aliases']]
        assert any(d['sha256'] == item['sha256'] for d in matching), item['source']

    short = read(BASE / '数据/共同规则短流汇总.json')['cases']
    assert len(short) == 73
    failures = [c for c in short if not c['completed']]
    assert {c['case'] for c in failures} == {'period-p5-ul', 'period-p5-dl', 'period-p10-ul', 'period-p10-dl'}
    assert all(c.get('worst_ue_p99_ms') is None and not c['flows'] for c in failures)
    for c in short:
        if c['completed']:
            assert abs(c['worst_ue_p99_ms'] - max(f['p99'] for f in c['flows'])) < 1e-9, c['case']
            assert all(f['samples'] == 4000 for f in c['flows'])
        if c.get('internal_flows'):
            assert c['internal_validation']['sum_residual_ns'] == 0
            for f in c['internal_flows']:
                assert len(f['segment_mean_ms']) == 15
                assert abs(sum(f['segment_mean_ms'].values()) - f['mean_total_ms']) < 1e-9
                assert abs(sum(f['same_slowest_40_segment_mean_ms'].values()) - f['slowest_40_mean_total_ms']) < 1e-9
    by_id = {c['case']: c for c in short}
    plots = read(BASE / '数据/重绘图片核验.json')
    assert plots['input_sha256'] == sha(BASE / '数据/共同规则短流汇总.json')
    for item in plots['plots']:
        assert sha(BASE / item['file']) == item['sha256']
        assert all(by_id[c]['completed'] for c in item['cases'])
    # Independent cohorts are deliberately retained separately.
    tdd = read(BASE / '数据/固定CPU_TDD汇总.json')
    long = read(BASE / '数据/固定负载长流汇总.json')
    assert (tdd['passed_conditions'], tdd['total_attempts'], tdd['measured_packets']) == (24, 25, 5112000)
    assert (long['passed_conditions'], long['measured_packets']) == (12, 2704000)
    assert sum(f['samples'] for c in tdd['cases'] for f in c['flows']) == 5112000
    assert sum(f['samples'] for c in long['cases'] for f in c['flows']) == 2704000
    common_tail = read(BASE / '数据/共同规则长流汇总.json')['cases']
    assert len(common_tail) == 4 and all(f['samples'] == 100000 for c in common_tail for f in c['flows'])
    # Rank reversal is an observed result, not a global-optimum statement.
    blocks = [[c for c in tdd['cases'] if c['cohort'] == 'long' and c['block'] == b] for b in [1, 2]]
    assert [min(rows, key=lambda c: c['worst_ue_p999_ms'])['d'] for rows in blocks] == [2, 1]

    page_checks = []
    for item in manifest:
        d = docs[item.get('id') or cat['experimentStages'][item['topic']]]
        assert d['sha256'] == sha(ROOT / item['source']) and d['snapshot'] == item['source']
        assert d['experimentStage'] == item['topic'] and cat['experimentStages'][item['topic']] == d['id']
        p = payload(d['id']); html = p['html']
        if item['topic'] == 'rfsim-startup-sync-design':
            assert d['group'] == 'research' and d['status'] == 'implemented-startup-validated'
            assert d['independentExperiment'] == item['topic']
            assert 'researchStep' not in d and 'stepExperiment' not in d
            for term in ['C 实现已完成','正缺口本身不等于死锁',
                         '待同步连接','真实射频','不是 UE 命令的启动时刻',
                         '65 个采样','8703 个采样','pending_sync','250.540']:
                assert term in html, term
            startup = read(ROOT/'说明/研究结果与分析/数据/RFsim突发末同步_启动验证_20261117.json')
            assert len(startup['on_cases']) == 4
            assert [c['accepted']['kind'] for c in startup['on_cases']] == ['D1','D2','D0','mixed']
            assert all(c['activated']['kind'] == 'mixed' and c['registered'] and c['ping_check']['received']==20 for c in startup['on_cases'])
            assert not startup['off_case']['business_started'] and startup['off_case']['RTT_ms'] is None
            assert len(p['toc']) >= 10 and html.count('<table') >= 5 and '<img' in html
            for origin_topic in ['research-results-index','step-1-experiment-1-knowledge','step-1-experiment-1-results']:
                other = next(x for x in docs.values() if x.get('topic') == origin_topic)
                assert '#/doc/' + d['id'] in payload(other['id'])['html']
            assert all(term in d['search'] for term in ['循环等待','方案 A','方案 B','真实射频'])
            assert '#/local' not in html
            page_checks.append({'id':d['id'],'kind':'rfsim-startup-design','implemented':True,
                                'onNativeStartsPassed':4,'offNativeStalls':1,
                                'newRadioLatencyResults':27,'canonicalSourceSHA':d['sha256']})
            continue
        if item['topic'] == 'source-latency-difference':
            contrast = read(ROOT/'说明/研究结果与分析/数据/源码与现在代码_授权门限反向对照_20261116.json')
            assert contrast['status'] == 'VERIFIED_NATIVE_A_B_A_CONTRAST'
            assert [c['received'] for c in contrast['cases']] == [60,60,60]
            for value in [c['ping']['avg_ms'] for c in contrast['cases']]:
                assert f'{value:.3f}' in html
            assert contrast['lower_mean_with_B_and_return_with_A']
            assert contrast['profile_confirmation']['received']==60
            assert '0.843' in html
            assert d['independentExperiment'] == item['topic']
            assert 'researchStep' not in d and 'stepExperiment' not in d
            assert all(term in d['search'] for term in ['时延差异','主动授权','0.829','空授权'])
            assert any('主要影响项' in h['title'] for h in p['toc'])
            for topic in ['research-results-index','step-1-experiment-1-results','step-1-experiment-1-commands']:
                other=next(x for x in docs.values() if x.get('topic')==topic)
                assert '#/doc/'+other['id'] in html
                assert '#/doc/'+d['id'] in payload(other['id'])['html']
            page_checks.append({'id':d['id'],'kind':'native-grant-A-B-A-cause','successfulPingRuns':3,
                                'samplesPerRun':60,'standalone':True,'canonicalSourceSHA':d['sha256']})
            continue
        if item['topic'] == 'original-startup-diagnosis':
            controls = read(ROOT/'说明/研究结果与分析/数据/第一步_原始程序启动控制变量.json')
            trials = controls['formal_trials']
            assert len(trials) == controls['formal_count'] == 12
            assert controls['older_retained'] == 19
            assert d['group'] == 'research' and d['status'] == 'completed-with-scope'
            assert 'researchStep' not in d and 'stepExperiment' not in d
            assert len(d['toc']) >= 15 and html.count('<table') >= 10
            for phrase in ['固定', '第三次是关键反例', '19 份现场记录', '4/4',
                           '原 C 代码本次没有修改', '17.023', '0.820673',
                           '自然启动失败率', '没有重新启动核心网']:
                assert phrase in html, phrase
            example = next(t for t in trials if t['outcome'] == 'PRE_SYNC_WAIT')
            for side in ['gnb', 'ue']:
                s = example['waiting_samples'][side]
                assert s['next_rx'] + s['requested_samples'] - s['last_received'] == s['shortfall']
                assert all(str(v) in html for v in s.values())
            assert '#/local' not in html and not re.search(r'\b[0-9a-f]{40,64}\b', H.unescape(re.sub('<[^>]*>', '', html)))
            hub = next(x for x in docs.values() if x.get('topic') == 'research-results-index')
            first = next(x for x in docs.values() if x.get('topic') == 'step-1-experiment-1-results')
            assert '#/doc/' + d['id'] in payload(hub['id'])['html']
            assert all('#/doc/' + x['id'] in html for x in [hub, first])
            assert all(term in d['search'] for term in ['采样', '核心网', '控制变量', '原因'])
            page_checks.append({'id': d['id'], 'kind': 'controlled-startup-diagnosis',
                                'formalTrials': 12, 'olderRetained': 19,
                                'hubMutualLinks': True, 'firstResultConcise': True, 'newRadioExperiments': 0,
                                'canonicalSourceSHA': d['sha256']})
            continue
        if item.get('status') == 'not-started' and not item.get('documentRole'):
            assert d['status'] == 'not-started'
            assert '尚未执行，暂无结果与分析' in html
            assert not any(tag in html for tag in ('<table', '<figure', '<pre', 'katex'))
            plan = next(x for x in docs.values() if x.get('topic') == item['planTopic'])
            assert d['researchStep'] == plan['researchStep'] == item['researchStep']
            assert d['title'] == plan['title'].replace('规划', '结果与分析')
            assert '#/doc/' + plan['id'] in html
            assert '#/doc/' + d['id'] in payload(plan['id'])['html']
            page_checks.append({'id': d['id'], 'title': d['title'], 'kind': 'not-started-placeholder',
                                'canonicalSourceSHA': d['sha256']})
            continue
        if item.get('documentRole') == 'results':
            assert d['parentTopic']=='step-1' and d['stepExperiment'] in range(1,6)
            assert d['title'].startswith(str(d['stepExperiment'])+'. ')
            for role in ['knowledge','commands']:
                target=next(x for x in docs.values() if x.get('documentRole')==role and x.get('stepExperiment')==d['stepExperiment'])
                assert '#/doc/'+target['id'] in html
                assert '#/doc/'+d['id'] in payload(target['id'])['html']
            assert 'E-SRC' not in html and 'E-MEAS' not in html and '#/local' not in html
            if d['stepExperiment']==1:
                current=current_group('ping',56)
                assert current['complete']==6600 and current['statistical']==6000
                assert f"{current['pooled']['RTT_ms']['mean']:.3f}" in html
                assert html.count('<table')==1 and '三轮正式对照尚未完成' in html
                assert not any(term in html for term in ['35 s','readFrame','8703'])
                assert '没有证明稳态 RTT' in html
            if d['stepExperiment']==3:
                assert d['status']=='complete'
                for head in [80,16]:
                    v=current_group('udp',256,head)['pooled']
                    assert f"{v['RTT_ms']['mean']:.3f}" in html and f"{v['RTT_ms']['max']:.3f}" in html
                    assert abs(v['UL_ms']['mean']+v['reply_ms']['mean']+v['DL_ms']['mean']-v['RTT_ms']['mean'])<1e-12
                assert '没有形成稳定时延收益的证据' in html and '284 B' in html
            if d['stepExperiment']==2:
                assert d['status']=='complete' and '44 B' in html
                for tool,head in [('ping',None),('udp',16)]:
                    g=current_group(tool,16,head)['pooled']
                    for value in [g['RTT_ms']['mean'],g['RTT_ms']['max'],g['interarrival_ms']['mean']]:
                        assert f"{value:.3f}" in html
                assert '实际间隔不同' in html and '慢包仍保留' in html
            if d['stepExperiment']==4:
                assert d['status']=='complete' and '39,600' in html and html.count('<img')==2
                for tool,head in [('ping',None),('udp',16)]:
                    for size in [56,256,1200]:
                        assert f"{current_group(tool,size,head)['pooled']['RTT_ms']['mean']:.3f}" in html
            if d['stepExperiment']==5:
                assert d['status']=='complete' and '不重复计数' in html
                assert f"{current_group('udp',256,16)['pooled']['RTT_ms']['mean']:.3f}" in html
            page_checks.append({'id':d['id'],'kind':'numbered-result-interface','experiment':d['stepExperiment'],'status':d['status'],'canonicalSourceSHA':d['sha256']})
            continue
        if item.get('researchStep') == 'step-1':
            assert d['status'] == item['status'] == 'partial'
            assert d['subexperiments'] == [1,2,3,4,5]
            source_knowledge=next(x for x in docs.values() if x.get('documentRole')=='knowledge' and x.get('stepExperiment')==1)
            source_html=payload(source_knowledge['id'])['html']
            tables=re.findall(r'<table>.*?</table>',source_html,re.S)
            source_table=next(t for t in tables if '源码文件（相对研究树）' in t)
            assert source_table.count('<tr>')==42
            assert '1880' in source_html and '168' in source_html and '不是全部时延结果都已重测' in source_html
            children=sorted([x for x in docs.values() if x.get('parentTopic')=='step-1' and x.get('documentRole')=='results'],key=lambda x:x['stepExperiment'])
            assert [x['stepExperiment'] for x in children]==[1,2,3,4,5]
            assert all('#/doc/'+x['id'] in html for x in children)
            html += ''.join(payload(x['id'])['html'] for x in children)
            assert 'E-SRC' not in html and 'E-MEAS' not in html
            assert '三轮正式对照尚未完成' in html
            legacy = read(ROOT/'说明/研究结果与分析/数据/第一步_三轮基线.json')
            formal = read(ROOT/'说明/研究结果与分析/数据/第一步_六条件正式对照.json')
            assert legacy['complete_transactions']==6600 and legacy['statistical_transactions']==6000
            for case in legacy['cases']:
                assert case['statistics']['RTT_ms']['mean']>0 and case['statistics']['RTT_ms']['max']>=case['statistics']['RTT_ms']['p99']
            assert formal['status']=='PASS' and len(formal['cases'])==18
            assert formal['complete_transactions']==39600 and formal['statistical_transactions']==36000
            assert formal['frozen_inputs_verified']==2308
            assert {(c['tool'],c['size'],c['repeat']) for c in formal['cases']} == {
                (t,z,r) for t in ['ping','udp'] for z in [56,256,1200] for r in [1,2,3]}
            for case in formal['cases']:
                assert case['complete']==2200 and case['statistical']==2000
                assert case['native_RTT_ms']['max']>=case['native_RTT_ms']['p99']
            completed = read(ROOT/'说明/研究结果与分析/数据/第一步_当前UDP256B基线.json')
            parent = ROOT/'说明/研究结果与分析/数据'/completed['parentSummary']
            assert completed['parent_sha256']==sha(parent)
            assert completed['cases']==[c for c in formal['cases'] if c['tool']=='udp' and c['size']==256]
            assert completed['complete_transactions']==6600 and completed['statistical_transactions']==6000
            for case in completed['cases']:
                assert case['native_RTT_ms']['mean']>0
            # Legacy datasets retain their own identity checks; current pages show only their applicable cohort.
            knowledge=next(x for x in docs.values() if x.get('knowledgeStep')=='step-1')
            assert '#/doc/'+knowledge['id'] in html
            plan=next(x for x in docs.values() if x.get('topic')==item['planTopic'])
            assert '#/doc/'+plan['id'] in html and '#/doc/'+d['id'] in payload(plan['id'])['html']
            original = read(ROOT/'说明/研究结果与分析/数据/第一步_原始程序原核心网复测.json')
            assert original['new_complete_transactions']==13320 and original['new_statistical_transactions']==12110
            assert original['same_input_version_AB_complete'] is False
            assert [a['completed'] for a in original['startup_attempts']]==[False,True,True]
            assert [a['gnb_continuous_tx'] for a in original['startup_attempts']]==[False,True,False]
            for group in ['original_default','original_gnb_continuous']:
                record=original[group]
                assert record['status']=='PASS' and record['complete']==6660 and record['statistical']==6055
                assert len(record['cases'])==4 and record['capture_correlated_packets']==13320
                assert record['N3_observed_QFI_counts']=={'type1_qfi0':6660,'type0_qfi9':6660}
                assert all(case['missing']==0 for case in record['cases'])
                # Historical aggregates remain validated as evidence; the concise current page need not reproduce every old value.
                for case in record['cases'][1:]:
                    assert case['tool_RTT_ms']['mean']>0 and case['tool_RTT_ms']['max']>=case['tool_RTT_ms']['p99']
            assert original['original_default']['cases'][-1]['tool_RTT_ms']['max']==17.0
            controls=read(ROOT/'说明/研究结果与分析/数据/第一步_原始程序启动控制变量.json')
            assert controls['formal_count']==12 and len(controls['formal_trials'])==12
            assert [(x['phase'],x['continuous'],x['valid_trials'],x['pre_sync_wait'],x['attached_ping_ok']) for x in controls['matrix']]==[
                ('d0_end',False,4,4,0),('mixed_dl_end',False,4,0,4),('d0_end',True,4,0,4)]
            assert all(x['valid_control'] and x['children_stopped'] and x['original_files_unchanged'] for x in controls['formal_trials'])
            for x in controls['formal_trials']:
                if x['outcome']=='PRE_SYNC_WAIT':
                    assert x['waiting_samples']['gnb']['shortfall']==65 and x['waiting_samples']['ue']['shortfall']==8703
            # Each saved waiting sample and its visible diagnosis table were checked in the independent diagnosis branch above.
            page_checks.append({'id':d['id'], 'kind':'first-step-five-numbered-experiments',
                'status':'partial','subexperiments':[1,2,3,4,5], 'formal18Transactions':39600,
                'formal18Statistical':36000,'baselineRunsReused':3,'newHeaderContrastRuns':6,
                'originalPingRTTAvailable':True,'newOriginalPingRuns':8,'newOriginalStartupAttempts':3,'newOriginalCompleteTransactions':13320,'newOriginalStatisticalTransactions':12110,'strictVersionABComplete':False,'controlledHeaderContrastComplete':True,'identicalRadioArrivalPhaseControlled':False,
                'canonicalSourceSHA':d['sha256']})
            continue
        assert html.count('<figure') >= 2 and '错误' in html
        assert 'FORMULAHOLDER' not in html and '原文路径未包含可展示图片' not in html
        assert '#/local' not in html, 'Explanations must have portable evidence, not workstation-only links'
        assert any(c in d['search'] for c in ['失败', '报错'])
        links = [H.unescape(url) for url in re.findall(r'href="([^"]+)"', html)]
        knowledge_links = []
        for url in links:
            if not url.startswith('#/doc/'):
                continue
            path, _, query = U.unquote(url).partition('?')
            target = docs[path.removeprefix('#/doc/')]
            anchor = U.parse_qs(query).get('anchor', [''])[0]
            if anchor:
                assert anchor in {h['id'] for h in target['toc']}, (d['title'], target['title'], anchor)
            if target['id'] in cat['knowledgeTopics'].values(): knowledge_links.append(target['id'])
        assert cat['knowledgeTopics'][item['topic']] in knowledge_links
        # Verify actual downloadable/rendered image bytes, not just Markdown paths.
        for url in re.findall(r'<img[^>]+src="([^"]+)"', html):
            path = ROOT / U.unquote(url)
            assert path.is_file(), url
            known = {f['sha256'] for f in provenance['figures'] + plots['plots']}
            assert sha(path) in known, url
            # Dimension attributes reserve space before lazy plot loading.
            header = path.read_bytes()[:24]
            width, height = int.from_bytes(header[16:20], 'big'), int.from_bytes(header[20:24], 'big')
            assert f'width="{width}" height="{height}"' in html
        page_checks.append({'id': d['id'], 'title': d['title'], 'figures': html.count('<figure'),
                            'knowledgeLinks': len(knowledge_links), 'canonicalSourceSHA': d['sha256']})
    report = {'status': 'PASS', 'shortConditions': 73, 'shortFailedBeforeBusiness': 4,
              'originalFigures': len(provenance['figures']), 'replottedFigures': len(plots['plots']),
              'exactSourceReports': len(source_reports), 'documents': page_checks,
              'scope': 'Portable aggregate/hash/link/identity checks; no new experiment or raw packet statistical recomputation.'}
    (ROOT / '校验/五类实验内容核验.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--radio-results', action='store_true',
                        help='Check the USRP and VRTSIM pages independently of historical benchmarks')
    args = parser.parse_args()
    if args.radio_results:
        check_radio_results()
    else:
        main()
