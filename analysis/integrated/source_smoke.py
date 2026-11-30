"""Online public-source integration check; no patient data or paid API calls."""
import json
import sources

def main():
    result = sources.enrich('metformin hydrochloride')
    assert result['dailymed'] or result['openfda'], 'Neither public label service returned validated reference evidence.'
    for key in ('dailymed', 'openfda'):
        record = result[key]
        if record:
            assert record['label_date'] and record['sections'] and record['content_sha256']
            print(key, record['source'], record['label_date'], record['freshness'])
        else:
            print(key, 'unavailable or no exact label match')
    identity = sources.rxnorm('metformin')
    assert identity['status'] == 'exact_concept_found', identity['note']
    print('RxNorm', identity['status'], identity['concepts'])
    try:
        index = sources.refresh_cdsco()
        print('CDSCO document references:', len(index['documents']))
    except (sources.requests.RequestException, ValueError) as error:
        print('CDSCO refresh unavailable; no approval verification claimed:', type(error).__name__)
    status = sources.source_status()
    print('DrugBank:', status['drugbank']['status'])
    print('Reviewed Indian catalog products:', status['indian_catalog']['record_count'])
    print('Real evaluation cases:', status['evaluation_data']['record_count'])

if __name__ == '__main__':
    main()
