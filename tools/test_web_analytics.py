import unittest
from web_analytics import report

class WebAnalytics(unittest.TestCase):
    def test_unconfigured(self):
        self.assertEqual(report('',{}),{'estado':'sin_configurar'})
    def test_report_stream_filter(self):
        requests=[]
        def api(body):
            requests.append(body)
            if len(requests)==1:return {'rows':[{'metricValues':[{'value':'12'},{'value':'15'},{'value':'21'}]}]}
            return {'rows':[{'metricValues':[{'value':'5'},{'value':'3'}]}]}
        result=report('fake',{'propertyId':'123','streamId':'456','measurementId':'G-ABC'},api)
        self.assertEqual(result['visitantes'],12)
        self.assertEqual(result['clics_apk'],5)
        self.assertEqual(result['visitantes_clic'],3)
        self.assertEqual(requests[0]['dimensionFilter']['filter']['fieldName'],'streamId')
        self.assertEqual(requests[1]['dimensionFilter']['andGroup']['expressions'][1]['filter']['stringFilter']['value'],'apk_download_click')
    def test_failure_not_zero(self):
        def api(body):raise OSError()
        self.assertEqual(report('fake',{'propertyId':'123','streamId':'456','measurementId':'G-ABC'},api),{'estado':'no_disponible'})
    def test_no_events(self):
        result=report('fake',{'propertyId':'123','streamId':'456','measurementId':'G-ABC'},lambda b:{})
        self.assertEqual(result['visitantes'],0)
        self.assertEqual(result['clics_apk'],0)
if __name__=='__main__':unittest.main()
