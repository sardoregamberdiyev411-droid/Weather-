import asyncio
import tempfile
import unittest
from pathlib import Path

from app.database import Database


class DatabaseWebhookDeduplicationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = Database(str(Path(self.temp_dir.name) / "test.sqlite3"))
        await self.db.init()

    async def asyncTearDown(self):
        self.temp_dir.cleanup()

    async def test_update_can_only_be_claimed_once(self):
        self.assertTrue(await self.db.claim_update(123456))
        self.assertFalse(await self.db.claim_update(123456))

    async def test_failed_update_can_be_retried(self):
        self.assertTrue(await self.db.claim_update(123457))
        await self.db.release_update(123457)
        self.assertTrue(await self.db.claim_update(123457))

    async def test_concurrent_duplicate_claims_are_atomic(self):
        results = await asyncio.gather(
            self.db.claim_update(123458),
            self.db.claim_update(123458),
        )
        self.assertEqual(sum(results), 1)


if __name__ == "__main__":
    unittest.main()
