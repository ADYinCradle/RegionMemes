package dev.tides;

import com.mojang.serialization.Codec;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.vehicle.DismountHelper;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.portal.TeleportTransition;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/** One shared court per world. Joining an ongoing encounter must never restart it. */
final class Arena extends SavedData {
    private static final Identifier SEA = Identifier.fromNamespaceAndPath(Tides.NAMESPACE, "still_sea");
    static final ResourceKey<Level> DIMENSION = ResourceKey.create(Registries.DIMENSION, SEA);
    private static final BlockPos CENTER = new BlockPos(8, 80, 8);
    private static final Vec3 THRONE = Vec3.atBottomCenterOf(CENTER.above());
    private static final String ORIGIN = Tides.NAMESPACE + ":origin";
    private static final String AFTER_VICTORY = Tides.NAMESPACE + ":victory";
    private static final SavedDataType<Arena> TYPE = new SavedDataType<>(SEA, () -> new Arena(false),
            Codec.BOOL.fieldOf("built").codec().xmap(Arena::new, data -> data.built));
    private static final Map<ServerLevel, Boolean> FIGHTING = new WeakHashMap<>();
    private boolean built;

    private Arena(boolean built) { this.built = built; }

    static boolean enter(ServerPlayer p) {
        ServerLevel sea = p.level().getServer().getLevel(DIMENSION);
        if (sea == null || sea.getDifficulty() == Difficulty.PEACEFUL) return error(p, "unavailable");
        if (p.isPassenger() || p.isVehicle() || p.level() == sea) return error(p, "entry");
        var center = ChunkPos.containing(CENTER);
        // Wait for entity storage as well as blocks, including after a server restart.
        var ticket = sea.getChunkSource().addTicketAndLoadWithRadius(TicketType.PLAYER_SPAWN, center, 2);
        sea.getServer().managedBlock(ticket::isDone);
        ticket.join();
        sea.waitForEntities(center, 2);
        var court = sea.getDataStorage().computeIfAbsent(TYPE);
        if (!court.built) court.build(sea);
        Vec3 arrival = safe(sea, THRONE.add(0, 0, 21));
        if (arrival == null) return error(p, "blocked");
        var living = sea.getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive);
        if (living.isEmpty()) {
            var boss = Tides.BOSS.get().create(sea, EntitySpawnReason.TRIGGERED);
            if (boss == null) return error(p, "missing");
            boss.snapTo(THRONE, 0, 0);
            if (!sea.noBlockCollision(null, boss.getBoundingBox()) || !sea.addFreshEntity(boss)) return error(p, "blocked");
            sea.getEntities(Tides.NPC.get(), n -> n.getPersistentData().getBooleanOr(AFTER_VICTORY, false))
                    .forEach(DeepseekNpc::discard);
        } else if (sea.players().isEmpty() && !p.isCreative() && !p.isSpectator()) {
            restart(living.getFirst());
        }
        CompoundTag from = new CompoundTag();
        from.store("world", Level.RESOURCE_KEY_CODEC, p.level().dimension());
        from.store("at", Vec3.CODEC, p.position());
        from.putFloat("yaw", p.getYRot());
        from.putFloat("pitch", p.getXRot());
        if (!travel(p, sea, arrival, 180, 0)) return error(p, "blocked");
        p.getPersistentData().put(ORIGIN, from);
        p.sendSystemMessage(Component.translatable("tides.enter"));
        return true;
    }

    private static void restart(WhaleEmpress boss) {
        boss.resetEncounter();
        boss.snapTo(THRONE, 0, 0);
        boss.setDeltaMovement(Vec3.ZERO);
    }

    static void victory(ServerLevel level, Vec3 where, ServerPlayer winner) {
        Vec3 spot = safe(level, where);
        if (spot == null && level.dimension() == DIMENSION) spot = safe(level, THRONE);
        if (spot == null) spot = where;
        var npc = Tides.NPC.get().create(level, EntitySpawnReason.TRIGGERED);
        if (npc == null) return;
        Vec3 toward = winner.position().subtract(spot);
        float yaw = (float) Math.toDegrees(Math.atan2(-toward.x, toward.z));
        npc.snapTo(spot, yaw, 0);
        npc.setYHeadRot(yaw);
        npc.setYBodyRot(yaw);
        npc.setCustomName(npc.getType().getDescription());
        npc.setCustomNameVisible(true);
        npc.getPersistentData().putBoolean(AFTER_VICTORY, true);
        if (!level.addFreshEntity(npc)) return;
        level.sendParticles(ParticleTypes.END_ROD, spot.x, spot.y + 1, spot.z, 46, .48, .85, .48, .035);
        TideEffects.sound(level, spot, net.minecraft.sounds.SoundEvents.AMETHYST_BLOCK_CHIME, 1.25F);
    }

    static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel sea) || sea.dimension() != DIMENSION) return;
        if (sea.players().stream().anyMatch(p -> p.isAlive() && !p.isCreative() && !p.isSpectator())) {
            FIGHTING.put(sea, true);
        } else if (FIGHTING.remove(sea) != null) {
            sea.getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).forEach(Arena::restart);
        }
    }

    static boolean leave(ServerPlayer p) {
        if (p.level().dimension() != DIMENSION || p.isPassenger() || p.isVehicle()) return error(p, "exit");
        CompoundTag from = p.getPersistentData().getCompoundOrEmpty(ORIGIN);
        var home = from.read("world", Level.RESOURCE_KEY_CODEC).map(p.level().getServer()::getLevel).orElse(null);
        var at = from.read("at", Vec3.CODEC).orElse(null);
        Vec3 dest = home == null || home == p.level() || at == null ? null : safe(home, at);
        if (dest == null) {
            var transition = p.findRespawnPositionAndUseSpawnBlock(false, TeleportTransition.DO_NOTHING);
            if (transition.newLevel() == p.level()) transition = TeleportTransition.createDefault(p, TeleportTransition.DO_NOTHING);
            home = transition.newLevel();
            dest = safe(home, transition.position());
        }
        if (dest == null || !travel(p, home, dest, from.getFloatOr("yaw", 0), from.getFloatOr("pitch", 0))) return error(p, "blocked");
        p.getPersistentData().remove(ORIGIN);
        p.sendSystemMessage(Component.translatable("tides.leave"));
        return true;
    }

    private static boolean travel(ServerPlayer p, ServerLevel level, Vec3 at, float yaw, float pitch) {
        if (!p.teleportTo(level, at.x, at.y, at.z, Set.of(), yaw, pitch, true)) return false;
        p.setDeltaMovement(Vec3.ZERO);
        p.resetFallDistance();
        return true;
    }

    private static Vec3 safe(ServerLevel level, Vec3 at) {
        BlockPos start = BlockPos.containing(at);
        if (!level.isInWorldBounds(start)) return null;
        for (var block : BlockPos.withinManhattan(start, 5)) {
            Vec3 feet = DismountHelper.findSafeDismountLocation(EntityTypes.PLAYER, level, block, true);
            if (feet == null) continue;
            var box = EntityTypes.PLAYER.getDimensions().makeBoundingBox(feet);
            if (level.getWorldBorder().isWithinBounds(box) && level.noCollision(box) && !level.containsAnyLiquid(box)
                    && !level.noBlockCollision(null, box.move(0, -.08, 0))) return feet;
        }
        return null;
    }

    private static boolean error(ServerPlayer p, String key) {
        p.sendSystemMessage(Component.translatable("tides." + key));
        return false;
    }

    private static void place(ServerLevel level, int x, int y, int z, Block block) {
        level.setBlock(CENTER.offset(x, y, z), block.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    }

    // A flat compass rose with luminous distance markers. All relief is beyond the fighting surface.
    private void build(ServerLevel sea) {
        if (sea.dimension() != DIMENSION || built) return;
        for (int x = -33; x <= 33; x++) for (int z = -33; z <= 33; z++) {
            double radius = Math.hypot(x, z);
            if (radius > 33) continue;
            double theta = Math.atan2(z, x);
            double spoke = Math.abs(Math.sin(theta * 4));
            double petal = 7 + 14 * Math.pow(1 - spoke, 2);
            boolean ring = Math.abs(radius - 9) < .5 || Math.abs(radius - 22) < .5 || Math.abs(radius - 27) < .5;
            Block tile = radius < petal ? Blocks.DARK_PRISMARINE : Blocks.DEEPSLATE_TILES;
            if (radius > 22) tile = Blocks.POLISHED_DEEPSLATE;
            if (Math.abs(radius - petal) < .8 || ring) tile = Blocks.PRISMARINE_BRICKS;
            if (radius < 2 || ring && spoke < .14) tile = Blocks.SEA_LANTERN;
            place(sea, x, -1, z, Blocks.BEDROCK);
            place(sea, x, 0, z, tile);
            if (radius >= 29) {
                for (int y = 1; y <= 4; y++) {
                    place(sea, x, y, z, y == 3 ? Blocks.DARK_PRISMARINE : y == 4 ? Blocks.CHISELED_TUFF_BRICKS : Blocks.DEEPSLATE_BRICKS);
                }
            }
        }
        for (int i = 0; i < 24; i++) {
            double angle = i * Math.PI / 12;
            int x = (int) Math.round(31 * Math.sin(angle)), z = (int) Math.round(31 * Math.cos(angle));
            int height = i % 3 == 0 ? 16 : 6 + i * 7 % 6;
            for (int y = 5; y <= height; y++) {
                int w = y == height || y == 5 ? 2 : 1;
                for (int u = -w; u <= w; u++) for (int v = -w; v <= w; v++) {
                    if (Math.abs(u) + Math.abs(v) > w + 1) continue;
                    Block rock = y == height - 1 ? Blocks.SEA_LANTERN : w == 2 ? Blocks.DARK_PRISMARINE : Blocks.POLISHED_BASALT;
                    place(sea, x + u, y, z + v, rock);
                }
            }
        }
        built = true;
        setDirty();
    }
}
