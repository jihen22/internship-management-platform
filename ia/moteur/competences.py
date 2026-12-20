"""Skill extraction from CVs and offers (item 25), dictionary based.

A reference list of skills (canonical name → spellings) is searched in the
text as whole words, accents and case ignored. Extra skills (for example the
skills listed on the platform's offers) can be added at call time, so the
dictionary grows with the offers.
"""

import re

from .texte import normaliser

REFERENTIEL = {
    # Languages
    'Python': ['python', 'python3'], 'Java': ['java', 'java ee', 'jee'],
    'JavaScript': ['javascript', 'js', 'ecmascript'], 'TypeScript': ['typescript', 'ts'],
    'C': ['langage c', 'c ansi'], 'C++': ['c++', 'cpp'], 'C#': ['c#', 'csharp'],
    'PHP': ['php'], 'Kotlin': ['kotlin'], 'Dart': ['dart'], 'R': ['langage r'], 'Go': ['golang'],
    'SQL': ['sql', 'mysql', 'postgresql', 'postgres', 'sqlite', 'oracle sql', 'pl/sql', 'plsql'],
    'NoSQL': ['nosql', 'mongodb', 'mongo', 'cassandra', 'redis'],
    'HTML/CSS': ['html', 'css', 'html5', 'css3', 'bootstrap', 'tailwind'],
    'Bash': ['bash', 'shell', 'scripting shell'],
    # Frameworks
    'Django': ['django', 'django rest framework', 'drf'], 'Flask': ['flask'], 'FastAPI': ['fastapi'],
    'Spring Boot': ['spring boot', 'spring', 'springboot'], 'React': ['react', 'reactjs', 'react.js'],
    'Angular': ['angular', 'angularjs'], 'Vue.js': ['vue', 'vuejs', 'vue.js'], 'Node.js': ['node', 'nodejs', 'node.js', 'express'],
    'Laravel': ['laravel', 'symfony'], 'Flutter': ['flutter'], '.NET': ['.net', 'asp.net', 'dotnet'],
    'REST': ['rest', 'api rest', 'restful', 'api'], 'GraphQL': ['graphql'],
    # Data / AI
    'pandas': ['pandas'], 'NumPy': ['numpy'], 'scikit-learn': ['scikit-learn', 'sklearn', 'scikit learn'],
    'TensorFlow': ['tensorflow', 'keras'], 'PyTorch': ['pytorch', 'torch'],
    'Machine learning': ['machine learning', 'apprentissage automatique', 'ml'],
    'Deep learning': ['deep learning', 'apprentissage profond', 'reseaux de neurones'],
    'NLP': ['nlp', 'traitement du langage naturel', 'traitement automatique du langage'],
    'Computer vision': ['computer vision', 'vision par ordinateur', 'opencv'],
    'Power BI': ['power bi', 'powerbi'], 'Tableau': ['tableau software'], 'Spark': ['spark', 'pyspark', 'hadoop'],
    'Data visualisation': ['data visualisation', 'data visualization', 'dataviz', 'matplotlib', 'seaborn'],
    'Statistiques': ['statistiques', 'statistics', 'statistique'], 'ETL': ['etl', 'talend', 'airflow'],
    # DevOps / systems / networks
    'Git': ['git', 'github', 'gitlab'], 'Docker': ['docker', 'conteneurisation'], 'Kubernetes': ['kubernetes', 'k8s'],
    'CI/CD': ['ci/cd', 'jenkins', 'github actions', 'gitlab ci', 'integration continue'],
    'Linux': ['linux', 'ubuntu', 'debian', 'centos', 'red hat'], 'Windows Server': ['windows server', 'active directory'],
    'Cloud': ['cloud', 'aws', 'azure', 'gcp', 'google cloud'], 'Ansible': ['ansible', 'terraform'],
    'Cisco': ['cisco', 'ccna'], 'TCP/IP': ['tcp/ip', 'tcp', 'routage', 'switching', 'vlan'],
    'VPN': ['vpn', 'ipsec', 'openvpn'], 'Zabbix': ['zabbix', 'nagios', 'supervision reseau'],
    'Wireshark': ['wireshark'], 'Virtualisation': ['virtualisation', 'vmware', 'proxmox', 'hyper-v'],
    # Security
    'Pentest': ['pentest', 'test d intrusion', 'tests d intrusion', 'penetration testing'],
    'OWASP': ['owasp'], 'Kali Linux': ['kali', 'kali linux', 'metasploit', 'burp'],
    'SIEM': ['siem', 'splunk', 'elk', 'wazuh'], 'Firewall': ['firewall', 'pare-feu', 'fortigate', 'pfsense'],
    'Cryptographie': ['cryptographie', 'cryptography', 'chiffrement', 'pki'], 'ISO 27001': ['iso 27001', 'iso27001'],
    # Embedded
    'STM32': ['stm32'], 'Arduino': ['arduino', 'raspberry pi', 'raspberry'], 'IoT': ['iot', 'internet des objets'],
    'MQTT': ['mqtt'], 'FreeRTOS': ['freertos', 'rtos', 'temps reel'], 'VHDL': ['vhdl', 'fpga'],
    # Methods
    'Agile/Scrum': ['agile', 'scrum', 'kanban', 'jira'], 'UML': ['uml', 'merise'],
    'Tests unitaires': ['tests unitaires', 'unit testing', 'pytest', 'junit', 'tdd'],
    'Figma': ['figma', 'ux', 'ui/ux'], 'Anglais': ['anglais', 'english', 'toeic', 'ielts'],
}


def _motif(orthographe):
    echappe = re.escape(normaliser(orthographe)).replace(r'\ ', r'[\s\-_]+')
    return re.compile(r'(?<![a-z0-9+#])' + echappe + r'(?![a-z0-9+#])')


_INDEX = None


def _index(supplementaires=()):
    global _INDEX
    if _INDEX is None:
        _INDEX = [(canon, _motif(o)) for canon, ortho in REFERENTIEL.items() for o in ortho]
    connus = {normaliser(c) for c in REFERENTIEL}
    extra = [(s.strip(), _motif(s)) for s in supplementaires
             if s and s.strip() and normaliser(s.strip()) not in connus and len(s.strip()) > 1]
    return _INDEX + extra


def extraire(texte, supplementaires=()):
    """Skills found in ``texte``, most cited first: ``[(skill, occurrences), ...]``."""
    texte = normaliser(texte)
    if not texte.strip():
        return []
    compte = {}
    for canon, motif in _index(supplementaires):
        n = len(motif.findall(texte))
        if n:
            compte[canon] = compte.get(canon, 0) + n
    return sorted(compte.items(), key=lambda kv: (-kv[1], kv[0]))


def canonique(competence):
    """Canonical name of a skill typed by a person ('postgres' → 'SQL')."""
    cle = normaliser(competence.strip())
    for canon, ortho in REFERENTIEL.items():
        if cle == normaliser(canon) or cle in (normaliser(o) for o in ortho):
            return canon
    return competence.strip()
