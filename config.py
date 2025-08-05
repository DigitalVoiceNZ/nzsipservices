

CONFIG = {
        'ldap': {
            'uri': 'ldap://nzsip.nz',
            'basedn': 'dc=nzsip,dc=nz',
            'search': '(cn=*%s*)',
            'searchAttributes': ["uid", "sn", "cn", "telephoneNumber"],
        },
        'port': 8892,
        'site_url': 'http://services.nzsip.nz/'
}


