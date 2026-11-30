import io,json,sys,unittest,urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from studio_actions_runner import failure_diagnostic,ORIGIN,Transport

class ActionDiagnosticsTests(unittest.TestCase):
    def test_runner_identifies_itself_to_edge_without_following_redirects(self):
        transport=Transport('a'*32);opener=MagicMock()
        with patch.object(transport,'token',return_value='private-identity'),patch('urllib.request.build_opener',return_value=opener) as factory:
            transport.request('claim','POST',b'{}')
        request=opener.open.call_args.args[0]
        self.assertEqual(request.get_header('User-agent'),'ArtVision-Studio-Runner/1.0')
        self.assertEqual(request.get_header('Authorization'),'Bearer private-identity')
        self.assertIsNone(factory.call_args.args[0].redirect_request(None,None,None,None,None,None))
    def test_gateway_error_preserves_status_and_identity_without_credentials(self):
        pat='ghp_fixturePrivateCredential000000000';jwt='a'*25+'.'+'b'*25+'.'+'c'*25
        transport=SimpleNamespace(last_action='claim',identity_host='runner.actions.githubusercontent.com',identity_claims={'sha':'abc','actor':'GGIANLUCAA','private_token':pat})
        error=urllib.error.HTTPError(ORIGIN+'/api/runner/'+'a'*32+'/claim',403,'Forbidden',{},io.BytesIO(json.dumps({'error':'Denied '+pat+' '+jwt}).encode()))
        result=failure_diagnostic(error,transport);body=json.dumps(result)
        self.assertEqual(result['http_status'],403);self.assertEqual(result['action'],'claim');self.assertEqual(result['identity_claims'],{'sha':'abc','actor':'GGIANLUCAA'})
        self.assertNotIn(pat,body);self.assertNotIn(jwt,body)
    def test_identity_endpoint_response_body_is_not_logged(self):
        error=urllib.error.HTTPError('https://runner.actions.githubusercontent.com/idtoken?private=value',401,'Unauthorized',{},io.BytesIO(b'{"error":"private credential"}'))
        result=failure_diagnostic(error,SimpleNamespace(last_action='claim'))
        self.assertEqual(result['http_status'],401);self.assertNotIn('server_error',result);self.assertNotIn('private',json.dumps(result))

if __name__=='__main__':unittest.main()
