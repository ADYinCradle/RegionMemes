package dev.beatjap.soldier;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.function.Predicate;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.util.Util;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.entity.EntityTypeTest;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

public final class SoldierSquads {
    private static final EntityTypeTest<Entity, FactionSoldier> SOLDIERS =
            EntityTypeTest.forClass(FactionSoldier.class);
    private static final int SEARCH_ATTEMPTS = 16;
    private static final double FRONT_CONE_COSINE = 0.9;
    private static final String MESSAGE = "commands.beatjap.squad.";

    private SoldierSquads() {}

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SquadConfig.SPEC, "beatjap-squads-server.toml");
        NeoForge.EVENT_BUS.addListener(SoldierSquads::tick);
        NeoForge.EVENT_BUS.addListener(SoldierSquads::registerCommands);
    }

    private static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) {
            return;
        }
        if (level == level.getServer().overworld() && level.getGameTime() % 200 == 0) {
            PatrolPasses.prune(level);
        }
        if (!allowsPatrols(level)
                || level.getGameTime() % SquadConfig.CHECK_INTERVAL.get() != 0
                || level.getOverworldClockTime() < 24000L * (SquadConfig.FIRST_DAY.get() - 1)
                || !level.getGameRules().get(GameRules.SPAWN_MOBS) || !level.getGameRules().get(GameRules.SPAWN_MONSTERS)) {
            return;
        }

        double chance = SquadConfig.SPAWN_CHANCE.get();
        var rolledPlayers = Util.toShuffledList(level.players().stream().filter(SoldierSquads::isActivePlayer)
                .filter(player -> level.getRandom().nextDouble() < chance), level.getRandom());
        if (rolledPlayers.isEmpty()) {
            return;
        }
        var population = loadedMembers(level);
        for (var player : rolledPlayers) {
            population.addAll(spawnNear(player, randomSize(level), population, EntitySpawnReason.PATROL));
        }
    }

    private static boolean allowsPatrols(ServerLevel level) {
        return level.dimension().equals(Level.OVERWORLD) && level.getDifficulty() != Difficulty.PEACEFUL
                && SquadConfig.ENABLED.get();
    }

    private static boolean isActivePlayer(ServerPlayer player) {
        return player.isAlive() && !player.isSpectator();
    }

    static boolean hasPlayerNearby(ServerLevel level, Vec3 position) {
        double radiusSquared = Mth.square((double) SquadConfig.DESPAWN_DISTANCE.get());
        return level.players().stream().anyMatch(player -> player.distanceToSqr(position) <= radiusSquared);
    }

    private static List<FactionSoldier> loadedMembers(ServerLevel level) {
        List<FactionSoldier> members = new ArrayList<>();
        for (ServerLevel dimension : level.getServer().getAllLevels()) {
            dimension.getEntities(SOLDIERS,
                    soldier -> soldier.isSquadMember() && soldier.getBattleId() == null && soldier.isAlive(), members);
        }
        return members;
    }

    private static List<FactionSoldier> spawnNear(ServerPlayer player, int size, List<FactionSoldier> population,
            EntitySpawnReason reason) {
        if (population.stream().map(FactionSoldier::getSquadId).distinct().count() >= SquadConfig.SERVER_CAP.get()) {
            return List.of();
        }
        ServerLevel level = player.level();
        var players = level.players().stream().filter(SoldierSquads::isActivePlayer).toList();
        double nearbySquared = Mth.square((double) SquadConfig.DESPAWN_DISTANCE.get());
        int playerCap = SquadConfig.PLAYER_CAP.get();
        var cappedPlayers = players.stream().filter(nearby -> population.stream()
                .filter(member -> member.level() == level && member.distanceToSqr(nearby) <= nearbySquared)
                .map(FactionSoldier::getSquadId).distinct().limit(playerCap).count() >= playerCap).toList();
        if (cappedPlayers.contains(player)) {
            return List.of();
        }

        int minDistance = Math.min(SquadConfig.MIN_DISTANCE.get(), SquadConfig.MAX_DISTANCE.get());
        int maxDistance = Math.min(Math.max(SquadConfig.MIN_DISTANCE.get(), SquadConfig.MAX_DISTANCE.get()),
                SquadConfig.DESPAWN_DISTANCE.get());
        if (maxDistance < minDistance) {
            return List.of();
        }
        var roster = Collections.nCopies(size, SoldierFaction.RI);
        double minSquared = Mth.square((double) minDistance);
        double maxSquared = Mth.square((double) maxDistance);
        Predicate<Vec3> allowed = pos -> player.distanceToSqr(pos) <= maxSquared
                && players.stream().allMatch(nearby -> outsidePlayerView(nearby, pos, minSquared, nearbySquared))
                && cappedPlayers.stream().noneMatch(nearby -> nearby.distanceToSqr(pos) <= nearbySquared);

        for (int attempt = 0; attempt < SEARCH_ATTEMPTS; attempt++) {
            double angle = level.getRandom().nextDouble() * Math.TAU;
            double distance = Math.sqrt(Mth.lerp(level.getRandom().nextDouble(), minSquared, maxSquared));
            BlockPos center = BlockPos.containing(player.getX() + Math.cos(angle) * distance, player.getY(),
                    player.getZ() + Math.sin(angle) * distance);
            var members = SquadSpawner.spawn(level, center, roster, allowed, reason);
            if (!members.isEmpty()) {
                return members;
            }
        }
        return List.of();
    }

    private static boolean outsidePlayerView(ServerPlayer player, Vec3 pos, double minSquared, double nearbySquared) {
        double distance = player.distanceToSqr(pos);
        if (distance > nearbySquared) {
            return true;
        }
        return distance >= minSquared
                && player.getViewVector(1.0F).dot(pos.add(0, 1, 0).subtract(player.getEyePosition()).normalize()) < FRONT_CONE_COSINE;
    }

    private static int randomSize(ServerLevel level) {
        int min = SquadConfig.MIN_SIZE.get();
        int max = SquadConfig.MAX_SIZE.get();
        return level.getRandom().nextInt(Math.min(min, max), Math.max(min, max) + 1);
    }

    private static void registerCommands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("beatjap")
                .then(Commands.literal("squad").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                        .then(Commands.literal("spawn")
                                .executes(context -> spawnCommand(context.getSource(), randomSize(context.getSource().getLevel())))
                                .then(Commands.argument("size", IntegerArgumentType.integer(SquadConfig.MIN_MEMBERS, SquadConfig.MAX_MEMBERS))
                                        .executes(context -> spawnCommand(context.getSource(), IntegerArgumentType.getInteger(context, "size")))))));
    }

    private static int spawnCommand(CommandSourceStack source, int size) throws CommandSyntaxException {
        var player = source.getPlayerOrException();
        if (!allowsPatrols(player.level()) || !isActivePlayer(player)) {
            source.sendFailure(Component.translatable(MESSAGE + "unavailable"));
            return 0;
        }
        int min = Math.min(SquadConfig.MIN_SIZE.get(), SquadConfig.MAX_SIZE.get());
        int max = Math.max(SquadConfig.MIN_SIZE.get(), SquadConfig.MAX_SIZE.get());
        if (size < min || size > max) {
            source.sendFailure(Component.translatable(MESSAGE + "invalid_size", min, max));
            return 0;
        }
        var members = spawnNear(player, size, loadedMembers(player.level()), EntitySpawnReason.EVENT);
        if (members.isEmpty()) {
            source.sendFailure(Component.translatable(MESSAGE + "no_spawn"));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable(MESSAGE + "spawned", members.size()), false);
        return members.size();
    }
}
