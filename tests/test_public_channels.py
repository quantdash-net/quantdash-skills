import unittest
from tools.public_channels import verified, TASKS, ROOT


class Channels(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(set(TASKS), {p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md')})

    def test_eligibility(self):
        slug = 'quantdash-stock-analysis'
        data = dict(owner=dict(handle='quantdash-net'), skill=dict(slug=slug, source='community'),
                    namespace=dict(canonicalName='@user_4b50b63b/' + slug), latestVersion=dict(version='0.3.1'))
        for channel in ('tencent', 'clawhub'):
            self.assertEqual(verified(data, channel, slug), '0.3.1')
            for changes in [dict(hidden=True), dict(reviewStatus='pending'), dict(latestVersion=dict(version='')),
                            dict(owner={}, namespace={}), dict(skill=dict(slug='another'))]:
                self.assertIsNone(verified(dict(data, **changes), channel, slug))
