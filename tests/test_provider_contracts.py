"""Provider payload/error contract tests use simulated HTTP, NOT real model inference."""
import asyncio
import pytest
import httpx
from backend import vision

class FakeClient:
    payload=None
    def __init__(self,*args,**kwargs):pass
    async def __aenter__(self):return self
    async def __aexit__(self,*args):pass
    async def post(self,url,**kwargs):
        type(self).payload={'url':url,**kwargs}
        request=httpx.Request('POST',url)
        return httpx.Response(200,json=self.response,request=request)

def test_openai_payload_contract(monkeypatch):
    monkeypatch.setattr(vision.config,'PROVIDER','openai')
    monkeypatch.setenv('VISION_API_KEY','test-placeholder-no-real-key')
    monkeypatch.setattr(FakeClient,'response',{'choices':[{'message':{'content':'إجابة اختبار تعاقدي'}}]},raising=False)
    monkeypatch.setattr(vision.httpx,'AsyncClient',FakeClient)
    result=asyncio.run(vision.understand(b'jpeg','اختبار',[],{}))
    content=FakeClient.payload['json']['messages'][-1]['content']
    assert content[-1]['image_url']['url'].startswith('data:image/jpeg;base64,')
    assert result['answer']=='إجابة اختبار تعاقدي'

def test_ollama_payload_contract(monkeypatch):
    monkeypatch.setattr(vision.config,'PROVIDER','ollama')
    monkeypatch.setattr(FakeClient,'response',{'message':{'content':'إجابة محاكاة'}},raising=False)
    monkeypatch.setattr(vision.httpx,'AsyncClient',FakeClient)
    asyncio.run(vision.understand(b'jpeg','اختبار',[],{}))
    assert FakeClient.payload['json']['messages'][-1]['images']
    assert FakeClient.payload['json']['stream'] is False

def test_upstream_timeout_is_sanitized(monkeypatch):
    class TimeoutClient(FakeClient):
        async def post(self,url,**kwargs):raise httpx.ReadTimeout('sensitive provider detail')
    monkeypatch.setattr(vision.config,'PROVIDER','openai')
    monkeypatch.setenv('VISION_API_KEY','test-placeholder-no-real-key')
    monkeypatch.setattr(vision.httpx,'AsyncClient',TimeoutClient)
    with pytest.raises(vision.ToolUnavailable) as e:asyncio.run(vision.understand(b'jpeg','اختبار',[],{}))
    assert 'sensitive' not in str(e.value)
