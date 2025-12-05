import asyncio
from core.fb_comment import FbComment

class Main:
    def __init__(self):
        self.fb_cmt = FbComment()
    async def run(self):
        await self.fb_cmt.main()

if __name__ == "__main__":
    asyncio.run(Main().run())