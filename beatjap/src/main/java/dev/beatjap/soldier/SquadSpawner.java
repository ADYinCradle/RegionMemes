package dev.beatjap.soldier;

import dev.beatjap.Beatjap;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;
import org.jspecify.annotations.Nullable;

public final class SquadSpawner {
    private static final Identifier SQUAD_LEADER = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "ri_squad");
    private static final int FORMATION_RADIUS = 3;

    private SquadSpawner() {}

    public static List<FactionSoldier> spawn(ServerLevel level, BlockPos center, int size, SoldierFaction faction) {
        return spawn(level, center, Collections.nCopies(size, faction));
    }

    public static List<FactionSoldier> spawn(ServerLevel level, BlockPos center, int size, SoldierFaction faction,
            Predicate<Vec3> allowedPosition) {
        return spawn(level, center, Collections.nCopies(size, faction), allowedPosition);
    }

    /** Spawns the ordered faction roster near the center's surface. The first member leads; failure returns an empty list. */
    public static List<FactionSoldier> spawn(ServerLevel level, BlockPos center, List<SoldierFaction> roster) {
        return spawn(level, center, roster, pos -> true);
    }

    static List<FactionSoldier> spawn(ServerLevel level, BlockPos center, List<SoldierFaction> roster,
            Predicate<Vec3> allowedPosition) {
        if (roster.isEmpty() || roster.size() > SquadConfig.MAX_MEMBERS || level.getDifficulty() == Difficulty.PEACEFUL) {
            return List.of();
        }
        BlockPos anchor = surface(level, center);
        if (anchor == null) {
            return List.of();
        }

        List<FactionSoldier> members = new ArrayList<>(roster.size());
        for (BlockPos column : BlockPos.spiralAround(anchor, FORMATION_RADIUS, Direction.EAST, Direction.SOUTH)) {
            SoldierFaction faction = roster.get(members.size());
            EntityType<FactionSoldier> type = typeFor(faction);
            BlockPos pos = surface(level, column);
            if (pos == null || Math.abs(pos.getY() - anchor.getY()) > 2
                    || !SpawnPlacementTypes.ON_GROUND.isSpawnPositionOk(level, pos, type)
                    || !allowedPosition.test(Vec3.atBottomCenterOf(pos))) {
                continue;
            }
            FactionSoldier soldier = type.create(level, EntitySpawnReason.EVENT);
            if (soldier == null) {
                return List.of();
            }
            soldier.snapTo(pos, level.getRandom().nextFloat() * 360.0F, 0.0F);
            if (!level.noCollision(soldier) || !level.isUnobstructed(soldier)) {
                continue;
            }
            Identifier unit = faction == SoldierFaction.RI && members.isEmpty() ? SQUAD_LEADER
                    : SoldierUnit.randomId(level.registryAccess(), faction, level.getRandom(), SQUAD_LEADER);
            if (unit == null) {
                return List.of();
            }
            soldier.setSpawnUnit(unit);
            if (soldier.getUnit() == null) {
                return List.of();
            }
            members.add(soldier);
            if (members.size() == roster.size()) {
                return addMembers(level, members);
            }
        }
        return List.of();
    }

    private static @Nullable BlockPos surface(ServerLevel level, BlockPos column) {
        ChunkPos chunkPos = ChunkPos.containing(column);
        var chunk = level.getChunkSource().getChunkNow(chunkPos.x(), chunkPos.z());
        if (chunk == null || !level.isPositionTickingWithEntitiesLoaded(chunkPos.pack())) {
            return null;
        }
        int x = column.getX();
        int z = column.getZ();
        int y = chunk.getHeight(Heightmap.Types.MOTION_BLOCKING, x & 15, z & 15) + 1;
        BlockPos pos = new BlockPos(x, y, z);
        return level.isOutsideBuildHeight(pos) || !level.canSeeSky(pos) || !level.getFluidState(pos.below()).isEmpty()
                || level.getBlockState(pos.below()).is(BlockTags.LEAVES) ? null : pos;
    }

    private static List<FactionSoldier> addMembers(ServerLevel level, List<FactionSoldier> members) {
        var roster = members.stream().map(FactionSoldier::getUUID).toList();
        for (FactionSoldier member : members) {
            member.joinSquad(roster);
            EventHooks.finalizeMobSpawn(member, level, level.getCurrentDifficultyAt(member.blockPosition()),
                    EntitySpawnReason.EVENT, null);
        }
        for (int i = 0; i < members.size(); i++) {
            if (!level.addFreshEntity(members.get(i))) {
                members.subList(0, i).forEach(FactionSoldier::discard);
                return List.of();
            }
        }
        return List.copyOf(members);
    }

    private static EntityType<FactionSoldier> typeFor(SoldierFaction faction) {
        return switch (faction) {
            case GUO -> Beatjap.NATIONALIST_SOLDIER.get();
            case GONG -> Beatjap.COMMUNIST_SOLDIER.get();
            case RI -> Beatjap.JAPANESE_SOLDIER.get();
            case WEI -> Beatjap.PUPPET_SOLDIER.get();
        };
    }
}
