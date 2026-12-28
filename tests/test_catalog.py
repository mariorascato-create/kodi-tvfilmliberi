import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'plugin.video.tvfilmliberi'))
from resources.lib import catalog, sources, net

TODAY = date.today().isoformat()
def film(i, **kw):
    return dict({'id': i, 'title': 'Film %s' % i, 'release_date': TODAY}, **kw)

class CatalogTests(unittest.TestCase):
    def test_dates(self):
        p = catalog.recent_params('it', 90, date(2026, 12, 28))
        self.assertEqual(p['release_date.lte'], '2026-12-28')
        self.assertEqual(p['release_date.gte'], '2026-09-29')
        self.assertEqual(p['region'], 'IT')

    def test_dedup_filter_order(self):
        movies = [film(1, _providers=[2]), film(1, _providers=[3]), film(2, adult=True),
                  film(3, release_date='2099-01-01'), film(4, release_date='2020-01-01'),
                  film(5, release_date='')]
        result = catalog.unique_movies(movies)
        self.assertEqual([x['id'] for x in result], [1, 4])
        self.assertEqual(result[0]['_providers'], [2,3])

    def test_scan_all_providers_and_failure(self):
        def fake(path, key, params, **kwargs):
            self.assertTrue(kwargs['strict'])
            if path == '/watch/providers/movie':
                return {'results': [{'provider_id':i, 'provider_name':str(i)} for i in [1,2,3]]}
            pid = int(params['with_watch_providers'])
            self.assertEqual(params['watch_region'], 'IT')
            if pid == 3:
                raise TimeoutError()
            return {'total_results': 21, 'total_pages': 2, 'results':[film(1),film(pid+1)]}
        with tempfile.TemporaryDirectory() as d, patch.object(sources, 'tmdb', side_effect=fake):
            r = catalog.scan(d, 'test', 'IT')
            self.assertEqual(len(r['reports']), 3)
            self.assertEqual(r['failed'], 1)
            self.assertEqual(len(r['movies']), 3)
            self.assertEqual(r['reports'][0]['pages'], 2)
            self.assertEqual(catalog.read(d,'IT'), r)

    def test_total_failure_preserves_previous(self):
        with tempfile.TemporaryDirectory() as d, patch.object(catalog, 'providers', return_value=[{'provider_id':1,'provider_name':'Test'}]), patch.object(sources,'tmdb',side_effect=TimeoutError):
            catalog.save(d, 'IT', {'movies':[film(1)]})
            with self.assertRaises(RuntimeError):
                catalog.scan(d,'test')
            self.assertEqual(catalog.read(d,'IT')['movies'][0]['id'],1)
            self.assertFalse(os.path.exists(catalog.path(d,'IT')+'.lock'))

    def test_search_pages(self):
        with patch.object(sources,'tmdb',return_value={'total_results':100,'total_pages':10,'results':[film(1)]}) as api:
            r,total,partial = catalog.search('test','test')
            self.assertEqual(len(r),1)
            self.assertEqual(api.call_count,5)
            self.assertTrue(partial)

    def test_year_params_and_validation(self):
        today = date(2026, 12, 28)
        p = catalog.year_params('1985', genre=28, available=True, region='it', today=today)
        self.assertEqual(p['primary_release_year'], 1985)
        self.assertEqual(p['primary_release_date.lte'], '1985-12-31')
        self.assertEqual(p['with_genres'], '28')
        self.assertEqual(p['watch_region'], 'IT')
        self.assertEqual(catalog.year_params('2026', today=today)['primary_release_date.lte'], '2026-12-28')
        self.assertNotIn('watch_region', catalog.year_params(2000, today=today))
        for bad in ['0', '1887', '2027', 'abcd', '2026.5']:
            with self.assertRaises(ValueError):
                catalog.valid_year(bad, today)

    def test_year_dedup_and_filter(self):
        today = date(2026, 12, 28)
        rows = [film(1, release_date='1985-01-01'), film(1, release_date='1985-01-01'),
                film(2, release_date='1984-12-31'), film(3, release_date='1985-11-01'),
                film(4, release_date='1985-12-01', adult=True)]
        self.assertEqual([x['id'] for x in catalog.year_movies(rows, 1985, today)], [3, 1])

    def test_search_title_by_year(self):
        response = {'total_results': 2, 'total_pages': 1,
                    'results': [film(1, release_date='1999-01-01'), film(2, release_date='2000-01-01')]}
        with patch.object(sources, 'tmdb', return_value=response) as api:
            r, total, partial = catalog.search('test', 'Film', year='1999')
            self.assertEqual(api.call_args.args[2]['primary_release_year'], 1999)
            self.assertEqual([m['id'] for m in r], [1])
            self.assertFalse(partial)

    def test_strict_no_stale(self):
        with tempfile.TemporaryDirectory() as d:
            net.set_cache_dir(d)
            url='https://example.com'
            with open(net._cache_file(url),'w') as f: f.write('old')
            with patch.object(net,'urlopen',side_effect=TimeoutError):
                self.assertEqual(net.fetch(url,ttl=0),'old')
                with self.assertRaises(TimeoutError): net.fetch(url,ttl=0,stale=False)

    def test_request_marker(self):
        with tempfile.TemporaryDirectory() as d:
            catalog.request(d)
            self.assertTrue(os.path.isfile(os.path.join(d,'catalog_refresh')))

if __name__ == '__main__':
    unittest.main()
