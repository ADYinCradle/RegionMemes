package dev.tides;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;

final class TestCourt {
    static void prepare(GameTestHelper test) {
        // GameTest forces only minecraft:empty's own chunk. The five-block test
        // floor may straddle a chunk seam. Keep all its entities ticking through
        // both tests with a 300-tick simulation ticket in the isolated QA world.
        var level = test.getLevel();
        var center = ChunkPos.containing(test.absolutePos(new BlockPos(2, 1, 2)));
        var ready = level.getChunkSource().addTicketAndLoadWithRadius(TicketType.PORTAL, center, 3);
        level.getServer().managedBlock(ready::isDone);
        ready.join();
        level.waitForEntities(center, 1);
        for (int x = 0; x < 5; x++) for (int z = 0; z < 5; z++) test.setBlock(x, 0, z, Blocks.STONE);
    }
}
