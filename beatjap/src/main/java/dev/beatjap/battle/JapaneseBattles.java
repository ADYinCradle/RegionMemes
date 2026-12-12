package dev.beatjap.battle;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.datafixers.util.Pair;
import dev.beatjap.Beatjap;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SquadSpawner;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import java.util.function.Function;
import java.util.function.Predicate;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.AddServerReloadListenersEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import org.jspecify.annotations.Nullable;

public final class JapaneseBattles {
    private static final BattleDevelopment DEVELOPMENT = new LocalDevelopment();
    private static final BlockCapability<Function, UUID> DUTY =
            BlockCapability.create(Identifier.parse("beatjapgun:battle_duty"), Function.class, UUID.class);
    private static final String COMMAND = "commands.beatjap.battle.";
    private static final int TARGET_RADIUS = 64;
    private static final int AUDIENCE_RADIUS = 96;
    private static final int DIRECTIONS = 8;
    private static final int MIN_SPAWN_DISTANCE = 48;
    private static final int MAX_SPAWN_DISTANCE = 80;

    private JapaneseBattles() {}

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, BattleConfig.SPEC, "beatjap-battles-server.toml");
        NeoForge.EVENT_BUS.addListener(JapaneseBattles::tick);
        NeoForge.EVENT_BUS.addListener(JapaneseBattles::registerCommands);
        NeoForge.EVENT_BUS.addListener(JapaneseBattles::join);
        NeoForge.EVENT_BUS.addListener(JapaneseBattles::leave);
        NeoForge.EVENT_BUS.addListener(BattleDemolition::detonate);
        NeoForge.EVENT_BUS.addListener((AddServerReloadListenersEvent event) -> event.addListener(
                Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "battle_names"), new BattleNames()));
    }

    static long day(ServerLevel level) {
        return Math.max(1L, Math.floorDiv(level.getOverworldClockTime(), 24000L) + 1);
    }

    private static boolean allowed(ServerLevel level) {
        return level.dimension().equals(Level.OVERWORLD) && BattleConfig.ENABLED.get()
                && level.getDifficulty() != Difficulty.PEACEFUL;
    }

    private static boolean eligible(ServerPlayer player) {
        return player.isAlive() && !player.isSpectator();
    }

    private static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level) || !level.dimension().equals(Level.OVERWORLD)
                || level.getGameTime() % 20 != 0) {
            return;
        }
        var data = BattleData.get(level);
        long time = level.getGameTime();
        if (data.pendingExits.values().removeIf(exit -> exit.apply(level))) data.setDirty();
        data.finishedBars.removeIf(finished -> {
            if (time < finished.removeAt()) {
                return false;
            }
            finished.bar().removeAllPlayers();
            return true;
        });
        for (var battle : List.copyOf(data.active.values())) {
            if (!allowed(level)) {
                finish(level, data, battle, false);
            } else if (battle.remaining() == 0) {
                finish(level, data, battle, true);
            } else if (time >= battle.deadline) {
                finish(level, data, battle, false);
            } else {
                if (battle.nextWaveSize() > 0 && time >= battle.nextWave) {
                    if (spawnWave(level, battle)) battle.nextPlacement = time;
                    data.setDirty();
                }
                if (time >= battle.nextPlacement) BattleDeployment.place(level, battle);
                refreshBar(level, battle);
            }
        }
        long day = day(level);
        if (!allowed(level) || day < BattleConfig.FIRST_DAY.get() || !level.getGameRules().get(GameRules.SPAWN_MOBS)
                || !level.getGameRules().get(GameRules.SPAWN_MONSTERS)) {
            return;
        }
        for (var player : level.players()) {
            if (eligible(player) && data.claimDailyRoll(player.getUUID(), day)
                    && level.getRandom().nextDouble() < BattleConfig.DAILY_CHANCE.get()) {
                var target = findTarget(player);
                if (target != null) {
                    var site = data.sites.get(cell(target));
                    if (site == null || day - site.lastDay() >= BattleConfig.COOLDOWN_DAYS.get()) {
                        start(level, target, null, true);
                    }
                }
            }
        }
    }

    private static @Nullable BlockPos findTarget(ServerPlayer player) {
        var level = player.level();
        Vec3 origin = player.position();
        var villager = level.getEntitiesOfClass(Villager.class, new AABB(player.blockPosition()).inflate(TARGET_RADIUS),
                candidate -> candidate.isAlive() && candidate.distanceToSqr(origin) <= TARGET_RADIUS * TARGET_RADIUS
                        && level.isVillage(candidate.blockPosition())).stream()
                .min(Comparator.comparingDouble(candidate -> candidate.distanceToSqr(origin))).orElse(null);
        if (villager != null) {
            var pois = level.getPoiManager();
            var position = villager.blockPosition();
            Predicate<BlockPos> nearby = pos -> pos.closerToCenterThan(origin, TARGET_RADIUS) && level.isLoaded(pos);
            return pois.findClosest(poi -> poi.is(PoiTypes.MEETING), nearby, position, 32, PoiManager.Occupancy.ANY)
                    .or(() -> pois.findClosest(poi -> poi.is(PoiTypes.HOME), nearby, position, 32, PoiManager.Occupancy.IS_OCCUPIED))
                    .orElse(position);
        }
        var respawn = player.getRespawnConfig();
        if (respawn != null && respawn.respawnData().dimension().equals(level.dimension())) {
            BlockPos pos = respawn.respawnData().pos();
            if (pos.closerToCenterThan(origin, TARGET_RADIUS) && level.isLoaded(pos)
                    && (respawn.forced() || level.getBlockState(pos).is(BlockTags.BEDS))) {
                return pos;
            }
        }
        return null;
    }

    private static long cell(BlockPos target) {
        ChunkPos chunk = ChunkPos.containing(target);
        return ChunkPos.pack(Math.floorDiv(chunk.x(), 4), Math.floorDiv(chunk.z(), 4));
    }

    /** Starts an attack at a chosen site, bypassing the random roll and site cooldown. */
    public static @Nullable Battle start(ServerLevel level, BlockPos target, @Nullable Integer force) {
        return start(level, target, force, false);
    }

    private static @Nullable Battle start(ServerLevel level, BlockPos target, @Nullable Integer force, boolean randomAttack) {
        if (!allowed(level) || !level.isLoaded(target) || !level.getWorldBorder().isWithinBounds(target)
                || (force != null && (force < 1 || force > BattleConfig.MAX_FORCE))) {
            return null;
        }
        var data = BattleData.get(level);
        Vec3 center = Vec3.atCenterOf(target);
        if (data.active.values().stream().anyMatch(battle -> horizontalDistanceSq(center, battle.target())
                <= 4 * AUDIENCE_RADIUS * AUDIENCE_RADIUS)) {
            return null;
        }
        int size = force == null ? developedForce(level, target) : force;
        long cell = cell(target);
        var site = data.sites.get(cell);
        var name = site == null ? BattleNames.choose(level.getSeed(), cell) : site.name();
        int occurrence = site == null ? 1 : Math.incrementExact(site.count());
        long time = level.getGameTime();
        var battle = new Battle(UUID.randomUUID(), target, name, BattleNames.suffix(size), occurrence, size,
                time + 1200L * BattleConfig.TIMEOUT_MINUTES.get(), time, randomAttack);
        if (!spawnWave(level, battle)) {
            return null;
        }
        data.active.put(battle.id(), battle);
        data.sites.put(cell, new BattleData.Site(cell, name, occurrence, day(level)));
        data.setDirty();
        BattleDeployment.place(level, battle);
        refreshBar(level, battle);
        var title = Component.translatable("battle.beatjap.start", battle.name());
        for (var player : battle.bar.getPlayers()) {
            player.connection.send(new ClientboundSetTitlesAnimationPacket(10, 60, 20));
            player.connection.send(new ClientboundSetTitleTextPacket(title));
        }
        return battle;
    }

    private static int developedForce(ServerLevel level, BlockPos target) {
        var players = nearbyPlayers(level, target, LocalDevelopment.RADIUS).stream().filter(JapaneseBattles::eligible).toList();
        return BattleConfig.force(DEVELOPMENT.score(level, target, players));
    }

    private static boolean spawnWave(ServerLevel level, Battle battle) {
        var target = battle.target();
        var random = level.getRandom();
        int firstDirection = random.nextInt(DIRECTIONS);
        int size = battle.nextWaveSize();
        double sector = Math.TAU / DIRECTIONS;
        battle.nextWave = level.getGameTime() + 100;
        for (int step = 0; step < DIRECTIONS; step++) {
            int direction = (firstDirection + step) % DIRECTIONS;
            int bit = 1 << direction;
            if ((battle.directions & bit) != 0) {
                continue;
            }
            for (int attempt = 0; attempt < 3; attempt++) {
                double angle = sector * (direction + (random.nextDouble() - 0.5) * 0.6);
                double distance = random.nextInt(MIN_SPAWN_DISTANCE + 4, MAX_SPAWN_DISTANCE - 3);
                var center = target.offset((int) Math.round(Math.cos(angle) * distance), 0,
                        (int) Math.round(Math.sin(angle) * distance));
                var members = SquadSpawner.spawn(level, center, size, SoldierFaction.RI, pos -> {
                    double distanceSq = horizontalDistanceSq(pos, target);
                    return distanceSq >= MIN_SPAWN_DISTANCE * MIN_SPAWN_DISTANCE
                            && distanceSq <= MAX_SPAWN_DISTANCE * MAX_SPAWN_DISTANCE
                            && level.getWorldBorder().isWithinBounds(pos);
                });
                if (!members.isEmpty()) {
                    for (var member : members) {
                        member.joinBattle(battle.id(), target);
                        battle.deploy(member.getUUID());
                    }
                    battle.directions |= bit;
                    battle.nextWave = level.getGameTime() + 20L * BattleConfig.WAVE_INTERVAL_SECONDS.get();
                    return true;
                }
            }
        }
        return false;
    }

    private static double horizontalDistanceSq(Vec3 pos, BlockPos target) {
        double x = pos.x - target.getX() - 0.5;
        double z = pos.z - target.getZ() - 0.5;
        return x * x + z * z;
    }

    private static List<ServerPlayer> nearbyPlayers(ServerLevel level, BlockPos target, int radius) {
        Vec3 center = Vec3.atCenterOf(target);
        return level.players().stream().filter(player -> player.distanceToSqr(center) <= radius * radius).toList();
    }

    private static void refreshBar(ServerLevel level, Battle battle) {
        int remaining = battle.remaining();
        battle.bar.setName(Component.translatable("battle.beatjap.remaining", battle.name(), remaining, battle.size));
        battle.bar.setProgress((float) remaining / battle.size);
        syncAudience(battle, nearbyPlayers(level, battle.target(), AUDIENCE_RADIUS));
    }

    private static void syncAudience(Battle battle, List<ServerPlayer> audience) {
        for (var player : List.copyOf(battle.bar.getPlayers())) {
            if (!audience.contains(player)) {
                battle.bar.removePlayer(player);
            }
        }
        audience.forEach(battle.bar::addPlayer);
    }

    public static boolean stop(ServerLevel level, Battle battle) {
        if (!level.dimension().equals(Level.OVERWORLD)) {
            return false;
        }
        var data = BattleData.get(level);
        if (data.active.get(battle.id()) != battle) {
            return false;
        }
        finish(level, data, battle, false);
        return true;
    }

    private static void finish(ServerLevel level, BattleData data, Battle battle, boolean defended) {
        data.active.remove(battle.id());
        data.setDirty();
        if (!defended) battle.anchors.forEach((member, anchor) ->
                new BattleDeployment(battle.id(), member, anchor, true).exit(level, data));
        for (UUID uuid : battle.members) {
            if (level.getEntity(uuid) instanceof FactionSoldier soldier && battle.id().equals(soldier.getBattleId())) {
                soldier.releaseBattleCaptive(level);
                soldier.discard();
            }
        }
        var message = Component.translatable("battle.beatjap." + (defended ? "defended" : "retreat"), battle.name());
        var audience = nearbyPlayers(level, battle.target(), AUDIENCE_RADIUS);
        battle.bar.setName(message);
        battle.bar.setProgress(0);
        syncAudience(battle, audience);
        audience.forEach(player -> player.sendSystemMessage(message));
        data.finishedBars.add(new BattleData.FinishedBar(battle.bar, level.getGameTime() + 60));
    }

    private static void join(EntityJoinLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel level && event.getEntity() instanceof FactionSoldier soldier
                && soldier.getBattleId() != null && !isActiveMember(level, soldier)) {
            event.setCanceled(true);
        }
    }

    public static boolean isActiveMember(ServerLevel level, FactionSoldier soldier) {
        return memberBattle(level, soldier) != null;
    }

    public static boolean isRandomMember(ServerLevel level, FactionSoldier soldier) {
        var battle = memberBattle(level, soldier);
        return battle != null && battle.randomAttack;
    }

    public static @Nullable BattlePost postFor(ServerLevel level, FactionSoldier soldier) {
        return postFor(level, soldier.getBattleId(), soldier.getUUID());
    }

    @SuppressWarnings("unchecked")
    public static @Nullable Pair<BlockPos, Runnable> dutyOrder(ServerLevel level, FactionSoldier soldier) {
        var battle = memberBattle(level, soldier);
        if (battle == null || !battle.deployKits || soldier.isBattleSapper() || soldier.getOwnerId() != null) return null;
        var anchor = battle.anchorFor(soldier.getUUID());
        if (anchor == null || level.getChunkSource().getChunkNow(anchor.getX() >> 4, anchor.getZ() >> 4) == null) return null;
        Function<Mob, Pair<BlockPos, Runnable>> order = level.getCapability(DUTY, anchor, battle.id());
        return order == null ? null : order.apply(soldier);
    }

    public static @Nullable BattlePost postFor(ServerLevel level, @Nullable UUID battleId, UUID member) {
        var battle = memberBattle(level, battleId, member);
        return battle == null ? null : battle.postFor(member);
    }

    /** Server thread. Accept the whole kit (equipment first, then reserves) or leave the destination unchanged. */
    public static boolean tryTransferKit(ServerLevel level, UUID battleId, UUID member, Predicate<ItemContainerContents> receiver) {
        var battle = memberBattle(level, battleId, member);
        if (battle == null || !battle.tryTransferKit(member, receiver)) return false;
        BattleData.get(level).setDirty();
        return true;
    }

    private static @Nullable Battle memberBattle(ServerLevel level, FactionSoldier soldier) {
        return memberBattle(level, soldier.getBattleId(), soldier.getUUID());
    }

    private static @Nullable Battle memberBattle(ServerLevel level, @Nullable UUID battleId, UUID member) {
        if (!level.dimension().equals(Level.OVERWORLD) || battleId == null) return null;
        var battle = BattleData.get(level).active.get(battleId);
        return battle != null && battle.members.contains(member) ? battle : null;
    }

    private static void leave(EntityLeaveLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel level && level.dimension().equals(Level.OVERWORLD)
                && event.getEntity() instanceof FactionSoldier soldier && soldier.getBattleId() != null) {
            var reason = soldier.getRemovalReason();
            if (reason == null || !(reason.shouldDestroy() || reason == Entity.RemovalReason.CHANGED_DIMENSION
                    || soldier.isDeadOrDying())) {
                return;
            }
            soldier.releaseBattleCaptive(level);
            var data = BattleData.get(level);
            var battle = data.active.get(soldier.getBattleId());
            if (battle != null && battle.members.remove(soldier.getUUID())) {
                var anchor = battle.anchorFor(soldier.getUUID());
                if (anchor != null) {
                    boolean fallen = reason == Entity.RemovalReason.KILLED || soldier.isDeadOrDying();
                    new BattleDeployment(battle.id(), soldier.getUUID(), anchor, !fallen).exit(level, data);
                }
                data.setDirty();
            }
        }
    }

    private static void registerCommands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("beatjap")
                .then(Commands.literal("battle").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                        .then(Commands.literal("start")
                                .executes(context -> startCommand(context.getSource(), null))
                                .then(Commands.argument("size", IntegerArgumentType.integer(1, BattleConfig.MAX_FORCE))
                                        .executes(context -> startCommand(context.getSource(), IntegerArgumentType.getInteger(context, "size")))))
                        .then(Commands.literal("stop").executes(context -> stopCommand(context.getSource())))));
    }

    private static int startCommand(CommandSourceStack source, @Nullable Integer force) throws CommandSyntaxException {
        var player = source.getPlayerOrException();
        if (!allowed(player.level()) || !eligible(player)) {
            source.sendFailure(Component.translatable(COMMAND + "unavailable"));
            return 0;
        }
        var target = findTarget(player);
        var battle = start(player.level(), target == null ? player.blockPosition() : target, force);
        if (battle == null) {
            source.sendFailure(Component.translatable(COMMAND + "no_start"));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable(COMMAND + "started", battle.name(), battle.size), false);
        return 1;
    }

    private static int stopCommand(CommandSourceStack source) throws CommandSyntaxException {
        var player = source.getPlayerOrException();
        var level = player.level();
        Vec3 position = player.position();
        var battle = level.dimension().equals(Level.OVERWORLD)
                ? BattleData.get(level).active.values().stream()
                        .filter(candidate -> candidate.target().closerToCenterThan(position, AUDIENCE_RADIUS))
                        .min(Comparator.comparingDouble(candidate -> candidate.target().distToCenterSqr(position))).orElse(null)
                : null;
        if (battle == null || !stop(level, battle)) {
            source.sendFailure(Component.translatable(COMMAND + "no_battle"));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable(COMMAND + "stopped", battle.name()), false);
        return 1;
    }
}
