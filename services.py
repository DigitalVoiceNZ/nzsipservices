
import asyncio
import sys

from twisted.internet.protocol import ReconnectingClientFactory
from twisted.protocols.basic import NetstringReceiver
from twisted.internet import reactor, task
from twisted.internet.threads import deferToThread
from twisted.internet.defer import inlineCallbacks
from twisted.web.server import Site
from twisted.web.static import File
from twisted.web import server, resource

from jinja2 import Environment, FileSystemLoader, select_autoescape
from twisted.python import log

import ldap

from config import CONFIG


ldp = None
class Directory(resource.Resource):

    def render_GET(self, request):

        q = request.args.get(b'q', [b''])[0].decode().upper()
        basedn = CONFIG['ldap']['basedn']
        searchAttribute = CONFIG['ldap']['searchAttributes']
        filterString = CONFIG['ldap']['search'].replace('%s', q)
        filter_data = []

        result = ldp.search_s(basedn, ldap.SCOPE_SUBTREE, filterString, searchAttribute)

        for dn, entry_attributes in result:
            sn = entry_attributes.get('sn')
            cn = entry_attributes.get('cn')
            uid = entry_attributes.get('uid')
            telephoneNumber = entry_attributes.get('telephoneNumber')

            if telephoneNumber and sn and cn and uid:
                if sn is not None: sn = sn[0].decode()
                if cn is not None: cn = cn[0].decode()
                if uid is not None: uid = uid[0].decode()
                if telephoneNumber is not None: telephoneNumber = telephoneNumber[0].decode()
                print(sn,cn,uid,telephoneNumber)

                if '#' in cn:
                    (prov, rest) = cn.split('#',1)
                    cn = f'{rest} ({prov})'

                filter_data.append({
                  'sn': sn,
                  'cn': cn,
                  'uid': uid,
                  'telephoneNumber': telephoneNumber
                })

        request.setHeader(b'Content-Type', b'application/xml')
        tmpl_res = env.get_template("results.xml")
        return tmpl_res.render(data=filter_data).encode('utf-8')




class Page(resource.Resource):

    isLeaf = True
    _template = None
    _part = None

    def __init__(self, *args, **kwargs):
        self._template = kwargs.pop('template', None)
        self._part = kwargs.pop('part', None)
        self._headers = kwargs.pop('headers', [])
        super().__init__(*args, **kwargs)

    def render_GET(self, request):
        if self._headers is not None:
            for i in self._headers:
                request.setHeader(i[0], i[1])
        return self._template.render(config=CONFIG, page=self._part).encode('utf-8')



if __name__ == "__main__":

    print('Phone Services for NZSIP')
    print('(C) Copyright 2025, Digital Voice New Zealand')
    print('Jared Quinn VK2WAY <jared@jaredquinn.info>')

    print('services.py starting up')
    print('')

    log.startLogging(sys.stdout)
    env = Environment(
        loader=FileSystemLoader("templates"),
        autoescape=select_autoescape(["html", "xml"])
    )

    tmpl_dirapp = env.get_template("directory.xml")

    ldp = ldap.initialize(CONFIG['ldap']['uri'])
    if 'binddn' in CONFIG['ldap']:
        ldp.simple_bind_s(CONFIG['ldap']['binddn'], CONFIG['ldap']['password'])


    root = resource.Resource()
    #root.putChild(b"", Page(template=tmpl_home, part='home'))
    root.putChild(b"cisco/directory", Page(template=tmpl_dirapp, headers=[(b'Content-Type', b'application/xml')]))
    root.putChild(b"cisco/search", Directory()),
    root.putChild(b"static", File("static"))

    site = Site(root)

    reactor.listenTCP(CONFIG.get('Port', 8892), site)
    reactor.run()

