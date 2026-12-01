package dev.beatjap.battle;

import dev.beatjap.Beatjap;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.RandomSupport;

final class LocalDevelopment implements BattleDevelopment {
    static final int RADIUS = 48;
    private static final int STRIDE = 4;
    private static final TagKey<Block> MARKERS = TagKey.create(Registries.BLOCK,
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "development_markers"));

    @Override
    public double score(ServerLevel level, BlockPos target, List<ServerPlayer> nearbyPlayers) {
        int armor = nearbyPlayers.stream().mapToInt(ServerPlayer::getArmorValue).sum();
        return JapaneseBattles.day(level) * BattleConfig.DAY_WEIGHT.get()
                + armor * BattleConfig.ARMOR_WEIGHT.get()
                + sampleMarkers(level, target) * BattleConfig.MARKER_WEIGHT.get();
    }

    private static int sampleMarkers(ServerLevel level, BlockPos target) {
        var pos = new BlockPos.MutableBlockPos();
        int count = 0;
        // One reproducible sample per 4x4x4 cell, using only chunks that are already loaded.
        for (int x = Math.floorDiv(target.getX() - RADIUS, STRIDE); x * STRIDE <= target.getX() + RADIUS; x++) {
            for (int z = Math.floorDiv(target.getZ() - RADIUS, STRIDE); z * STRIDE <= target.getZ() + RADIUS; z++) {
                var chunk = level.getChunkSource().getChunkNow((x * STRIDE) >> 4, (z * STRIDE) >> 4);
                if (chunk == null) {
                    continue;
                }
                for (int y = Math.floorDiv(target.getY() - RADIUS, STRIDE); y * STRIDE <= target.getY() + RADIUS; y++) {
                    long seed = RandomSupport.mixStafford13(BlockPos.asLong(x, y, z));
                    pos.set(x * STRIDE + (int) (seed & 3), y * STRIDE + (int) ((seed >>> 2) & 3),
                            z * STRIDE + (int) ((seed >>> 4) & 3));
                    if (pos.distSqr(target) <= RADIUS * RADIUS && !level.isOutsideBuildHeight(pos)
                            && chunk.getBlockState(pos).is(MARKERS)) {
                        count++;
                    }
                }
            }
        }
        return count;
    }
}
