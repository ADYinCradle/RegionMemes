package dev.beatjap.battle;

import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;

@FunctionalInterface
public interface BattleDevelopment {
    double score(ServerLevel level, BlockPos target, List<ServerPlayer> nearbyPlayers);
}
