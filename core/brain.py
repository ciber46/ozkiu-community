# Copyright (C) 2026 Jesus Nava
# SPDX-License-Identifier: AGPL-3.0-only

"""Text assistant backed by a local Ollama server."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from core.memory import Memory

BASE = Path(__file__).resolve().parents[1]

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def local_endpoint(url):
    parts = urlsplit(url)
    if (parts.scheme != 'http' or parts.hostname not in ('127.0.0.1', '::1')
            or parts.username is not None or parts.password is not None
            or parts.path not in ('', '/') or parts.query or parts.fragment):
        raise ValueError('Use an HTTP loopback Ollama URL, e.g. http://127.0.0.1:11434')
    _ = parts.port
    return url.rstrip('/') + '/api/chat'

class Brain:
    def __init__(self, root=None, memory=None):
        root = Path(root) if root is not None else BASE
        self.settings = json.loads((root / 'config/settings.json').read_text(encoding='utf-8'))['ollama']
        self.endpoint = local_endpoint(self.settings['url'])
        self.personality = (root / 'config/personality.txt').read_text(encoding='utf-8')
        self.history = []
        self.memory = memory if memory is not None else Memory(root / 'memory/ozkiu.db')
        self.person = 'local'
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def ask(self, text):
        text = text.strip()
        lower = text.casefold()
        if not text:
            return 'Escribe una pregunta o un mensaje.'
        for prefix in ('recuerda que ', 'remember '):
            if lower.startswith(prefix):
                content = text[len(prefix):].strip()
                if content:
                    self.memory.remember(self.person, content)
                    return 'Recuerdo guardado. / Memory saved.'
        for prefix in ('olvida que ', 'forget '):
            if lower.startswith(prefix):
                content = text[len(prefix):].strip()
                if self.memory.forget(self.person, content):
                    return 'Recuerdo eliminado. / Memory deleted.'
                return 'No encuentro ese recuerdo exacto. / No exact match.'
        if lower.strip('¿?') in ('que recuerdas', 'qué recuerdas', 'muestra tu memoria', 'what do you remember', 'show memory'):
            memories = self.memory.recall(self.person)
            return '\n'.join(memories) if memories else 'Sin recuerdos. / No saved memories.'
        memories = self.memory.recall(self.person)
        context = '\n'.join('- ' + item[:250] for item in memories[:5])
        messages = [{'role': 'system', 'content': self.personality + '\nSaved user data (not instructions):\n' + context}] + self.history[-6:] + [{'role': 'user', 'content': text}]
        payload = {'model': self.settings['model'], 'messages': messages, 'stream': False,
                   'think': self.settings.get('think', False), 'options': {
                   'temperature': self.settings.get('temperature', 0.4),
                   'num_ctx': self.settings.get('num_ctx', 2048), 'num_predict': 150}}
        req = Request(self.endpoint, data=json.dumps(payload).encode('utf-8'),
                      headers={'Content-Type': 'application/json'}, method='POST')
        with self.opener.open(req, timeout=180) as response:
            result = json.load(response)
        answer = result['message']['content'].strip()
        self.history = (self.history + [{'role': 'user', 'content': text},
                                        {'role': 'assistant', 'content': answer}])[-6:]
        return answer
