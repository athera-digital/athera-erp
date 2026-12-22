from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Existing instances get the default segment UMKM: tag their clients."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["athera.client.instance"].with_context(active_test=False).search([])._sync_segment_tag()
