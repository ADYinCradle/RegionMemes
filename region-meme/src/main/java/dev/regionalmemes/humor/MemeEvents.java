package dev.regionalmemes.humor;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.animal.equine.AbstractHorse;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.memory.WalkTarget;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.block.BreakBlockEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.attachment.IAttachmentHolder;

public final class MemeEvents {
    private static final int INTERVAL = 20;
    private static final int SPRINT_INTERVAL = 4;
    public static final long DAY = 24000;
    private static final Identifier RESIDENCE = Humor.id("system/residence");
    private static final Map<ServerLevel, Runtime> LEVELS = new WeakHashMap<>();

    private record Key(Identifier rule, int step, Village.Id village, String actor) {}
    private record PairKey(Identifier rule, UUID villager) {}
    private record Pair(UUID other, long until) {}
    private record Visit(Village.Id village, boolean inside) {}
    private record Gaze(UUID villager, int ticks) {}
    private record Broken(UUID player, BlockPos pos, BlockState state) {}
    private record Lock(Identifier rule, long until) {}
    private record Fight(Identifier rule, UUID villager, UUID player, long until) {}

    private static final class Runtime {
        final Map<Key, Long> cooldowns = new HashMap<>();
        final Map<Key, UUID> speakers = new HashMap<>();
        final Map<Key, Long> sprints = new HashMap<>();
        final Map<PairKey, Pair> pairs = new HashMap<>();
        final Map<UUID, Visit> visits = new HashMap<>();
        final Map<UUID, Gaze> gazes = new HashMap<>();
        final Set<Key> snow = new HashSet<>();
        final Map<BlockPos, Lock> locks = new HashMap<>();
        final List<Fight> fights = new ArrayList<>();
        final List<Broken> broken = new ArrayList<>();
    }

    private static Runtime runtime(ServerLevel level) { return LEVELS.computeIfAbsent(level, key -> new Runtime()); }

    static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var runtime = runtime(level);
        HumorTrades.tick(level);
        if (!Humor.enabled()) {
            runtime.visits.clear();
            runtime.gazes.clear();
            runtime.sprints.clear();
            runtime.pairs.clear();
            runtime.snow.clear();
            runtime.fights.clear();
            runtime.broken.clear();
        }

        long now = level.getGameTime();
        if (!runtime.broken.isEmpty()) {
            var broken = List.copyOf(runtime.broken);
            runtime.broken.clear();
            for (var entry : broken) {
                if (!(level.getEntity(entry.player) instanceof ServerPlayer player)
                        || !Decoration.loaded(level, entry.pos) || level.getBlockState(entry.pos).equals(entry.state)) continue;
                Humor.villageAt(level, entry.pos).ifPresent(village ->
                        nearby(level, village, player, Meme.Trigger.BREAK_BLOCK, entry.pos, entry.state));
            }
        }
        boolean lookRules = hasTrigger(Meme.Trigger.LOOK);
        if (lookRules) {
            for (var player : level.players()) if (eligible(player)) look(level, player, runtime);
        } else {
            runtime.gazes.clear();
        }
        if (now % SPRINT_INTERVAL == 0 && hasTrigger(Meme.Trigger.SPRINT_PAST)) {
            for (var player : level.players()) {
                boolean movingFast = player.isSprinting() || player.getVehicle() instanceof AbstractHorse horse
                        && horse.getDeltaMovement().horizontalDistanceSqr() > .01;
                if (eligible(player) && movingFast) {
                    Villages.get(level).at(player.blockPosition(), Villages.NEAR).ifPresent(village ->
                            nearby(level, village, player, Meme.Trigger.SPRINT_PAST, player.blockPosition(), null));
                }
            }
        }
        if (now % INTERVAL != 0) return;
        runtime.cooldowns.values().removeIf(time -> time <= now);
        runtime.sprints.values().removeIf(time -> now - time > SPRINT_INTERVAL);
        runtime.pairs.values().removeIf(pair -> pair.until <= now);
        runtime.locks.values().removeIf(lock -> lock.until <= now);
        if (!level.isRaining()) runtime.snow.clear();
        runtime.fights.removeIf(fight -> !fight(level, fight));

        var online = new HashSet<UUID>();
        var occupied = new HashMap<Village, List<ServerPlayer>>();
        var data = Villages.get(level);
        for (var player : level.players()) {
            if (!eligible(player)) continue;
            online.add(player.getUUID());
            var found = data.at(player.blockPosition(), Villages.NEAR).or(() -> data.discover(level, player.blockPosition()));
            if (found.isEmpty()) {
                runtime.visits.remove(player.getUUID());
                continue;
            }
            var village = found.get();
            boolean inside = village.contains(player.blockPosition(), 0);
            var previous = runtime.visits.put(player.getUUID(), new Visit(village.id(), inside));
            if (previous == null || !village.id().equals(previous.village)) {
                nearby(level, village, player, Meme.Trigger.ENTER_VILLAGE, player.blockPosition(), null);
            } else {
                if (inside && previous.inside) recordResidence(player, village, INTERVAL);
            }
            nearby(level, village, player, Meme.Trigger.NEAR, player.blockPosition(), null);
            occupied.computeIfAbsent(village, ignored -> new ArrayList<>()).add(player);
        }
        runtime.visits.keySet().retainAll(online);
        runtime.gazes.keySet().retainAll(online);
        runtime.speakers.keySet().removeIf(key -> HumorData.memes.get(key.rule) == null);
        for (var entry : occupied.entrySet()) {
            var village = entry.getKey();
            var players = entry.getValue();
            var player = players.getFirst();
            Decoration.apply(level, village);
            var center = village.center();
            nearby(level, village, player, Meme.Trigger.VILLAGE_TICK, center, null);
            nearby(level, village, player, Meme.Trigger.DAILY, center, null);
            if (Decoration.loaded(level, center)) {
                var weather = center.atY(level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING,
                        center.getX(), center.getZ()));
                if (level.isRaining() && level.getBiome(weather).value().getPrecipitationAt(weather, level.getSeaLevel())
                        == Biome.Precipitation.SNOW) {
                    nearby(level, village, player, Meme.Trigger.SNOW, weather, null);
                }
            }
            if (hasTrigger(Meme.Trigger.VILLAGER_PAIR)) pairs(level, village, players);
        }
        FeudRules.tick(level);
    }

    static void villagerTick(EntityTickEvent.Post event) {
        if (event.getEntity() instanceof Villager villager && villager.level() instanceof ServerLevel level
                && (level.getGameTime() + villager.getId()) % 40 == 0) Humor.assignOrigin(level, villager);
    }

    private static boolean eligible(ServerPlayer player) { return player.isAlive() && !player.isSpectator(); }

    private static boolean hasTrigger(Meme.Trigger trigger) {
        return HumorData.memes.entrySet().stream().anyMatch(entry ->
                Humor.enabled(entry.getKey()) && entry.getValue().steps.stream().anyMatch(step -> step.trigger() == trigger));
    }

    static long day(ServerLevel level) { return Math.floorDiv(level.getOverworldClockTime(), DAY); }

    private static boolean spawnIn(ServerPlayer player, Village village) {
        if (!(player.level() instanceof ServerLevel level)) return false;
        var config = player.getRespawnConfig();
        var spawn = config == null ? level.getServer().overworld().getRespawnData() : config.respawnData();
        return spawn.dimension().equals(level.dimension()) && village.contains(spawn.pos(), 0);
    }

    static Optional<Village> respawnVillage(ServerPlayer player) {
        if (!(player.level() instanceof ServerLevel level)) return Optional.empty();
        var config = player.getRespawnConfig();
        var spawn = config == null ? level.getServer().overworld().getRespawnData() : config.respawnData();
        var home = level.getServer().getLevel(spawn.dimension());
        if (home == null) return Optional.empty();
        return Villages.get(home).at(spawn.pos(), 0).or(() -> Decoration.loaded(home, spawn.pos())
                ? Humor.villageAt(home, spawn.pos()) : Optional.empty());
    }

    private static IAttachmentHolder globalActor(Meme.Context context, Meme.Scope scope) {
        return switch (scope) {
            case GLOBAL_PLAYER -> (IAttachmentHolder) context.player();
            case GLOBAL_VILLAGER -> (IAttachmentHolder) context.speaker();
            default -> null;
        };
    }

    private static boolean global(Meme.Scope scope) {
        return scope == Meme.Scope.GLOBAL_PLAYER || scope == Meme.Scope.GLOBAL_VILLAGER;
    }

    private static String historyKey(Meme.Context context, String key) { return context.rule() + "/" + key; }

    public static void recordResidence(ServerPlayer player, Village village, long ticks) {
        if (ticks <= 0 || !village.contains(player.blockPosition(), 0) || !spawnIn(player, village)) return;
        var data = village.state(RESIDENCE);
        String key = player.getStringUUID();
        long previous = data.getLongOr(key, 0);
        long total = previous + Math.min(ticks, 3650 * DAY - previous);
        if (total > previous) {
            data.putLong(key, total);
            village.setState(RESIDENCE, data);
        }
    }

    static boolean resides(ServerPlayer player, Village village, int days) {
        return spawnIn(player, village) && village.state(RESIDENCE).getLongOr(player.getStringUUID(), 0) >= days * DAY;
    }

    static boolean remembered(Meme.Context context, String key, Meme.Scope scope) {
        if (global(scope)) {
            var holder = globalActor(context, scope);
            return holder != null && holder.getExistingData(Humor.MEME_HISTORY)
                    .map(data -> data.getBooleanOr(historyKey(context, key), false)).orElse(false);
        }
        String actor = context.scope(scope);
        return actor != null && context.village().state(context.rule()).getCompoundOrEmpty("flags")
                .getBooleanOr(key + "/" + actor, false);
    }

    static void remember(Meme.Context context, String key, Meme.Scope scope, boolean value) {
        if (global(scope)) {
            var holder = globalActor(context, scope);
            if (holder != null) {
                var data = holder.getData(Humor.MEME_HISTORY);
                if (value) data.putBoolean(historyKey(context, key), true);
                else data.remove(historyKey(context, key));
            }
            return;
        }
        String actor = context.scope(scope);
        if (actor == null) return;
        var state = context.village().state(context.rule());
        var flags = state.getCompoundOrEmpty("flags");
        if (value) flags.putBoolean(key + "/" + actor, true);
        else flags.remove(key + "/" + actor);
        state.put("flags", flags);
        context.village().setState(context.rule(), state);
    }

    private static void nearby(ServerLevel level, Village village, ServerPlayer player, Meme.Trigger trigger,
            BlockPos pos, BlockState block) {
        var runtime = runtime(level);
        for (var entry : HumorData.memes.entrySet()) {
            var id = entry.getKey();
            if (!Humor.enabled(id)) continue;
            var steps = entry.getValue().steps;
            for (int i = 0; i < steps.size(); i++) {
                var step = steps.get(i);
                if (step.trigger() != trigger || !step.place(village)) continue;
                var group = new Key(id, i, village.id(), "village");
                if (trigger == Meme.Trigger.DAILY && village.state(id).getLongOr("day/" + i, Long.MIN_VALUE) >= day(level)) continue;
                if (trigger == Meme.Trigger.SNOW && runtime.snow.contains(group)) continue;
                var key = new Key(id, i, village.id(), player.getStringUUID());
                var previous = runtime.speakers.get(key);
                var candidates = (trigger == Meme.Trigger.VILLAGE_TICK || trigger == Meme.Trigger.NEAR)
                        && !step.requiresSpeaker() && step.origins().isEmpty()
                        ? List.<Villager>of() : villagers(level, pos, step.range()).stream()
                        .filter(villager -> village.contains(villager.blockPosition(), step.margin())
                                && step.origin(villager, step.origins()))
                        .filter(villager -> trigger != Meme.Trigger.NEAR || player.distanceToSqr(villager) <= step.range() * step.range())
                        .filter(villager -> trigger != Meme.Trigger.NEAR || step.once() != Meme.Scope.GLOBAL_VILLAGER
                                || !remembered(new Meme.Context(id, level, village, player, villager, null, pos, block, null, null),
                                        "once/" + key.step, step.once()))
                        .sorted(Comparator.comparing((Villager v) -> v.getUUID().equals(previous))
                                .thenComparingDouble(v -> v.distanceToSqr(Vec3.atCenterOf(pos)))).toList();
                var speaker = candidates.isEmpty() ? null : candidates.getFirst();
                if (speaker == null && (!step.origins().isEmpty() || step.requiresSpeaker() || trigger == Meme.Trigger.SPRINT_PAST)) continue;
                if (trigger == Meme.Trigger.SPRINT_PAST) {
                    long now = level.getGameTime();
                    var last = runtime.sprints.put(key, now);
                    if (last != null && now - last <= SPRINT_INTERVAL) continue;
                }
                var context = new Meme.Context(id, level, village, player, speaker, null, pos, block, null, null);
                if (trigger == Meme.Trigger.DAILY) {
                    var state = village.state(id);
                    state.putLong("day/" + i, day(level));
                    village.setState(id, state);
                }
                if (trigger == Meme.Trigger.SNOW) runtime.snow.add(group);
                if (apply(step, i, context, false) && speaker != null && trigger == Meme.Trigger.NEAR) {
                    runtime.speakers.put(key, speaker.getUUID());
                }
            }
        }
    }

    private static List<Villager> villagers(ServerLevel level, BlockPos pos, double range) {
        return level.getEntitiesOfClass(Villager.class, new AABB(pos).inflate(range),
                villager -> villager.isAlive() && villager.distanceToSqr(Vec3.atCenterOf(pos)) <= range * range);
    }

    private static void look(ServerLevel level, ServerPlayer player, Runtime runtime) {
        if (Villages.get(level).at(player.blockPosition(), Villages.NEAR).isEmpty()) {
            runtime.gazes.remove(player.getUUID());
            return;
        }
        double range = 48;
        Vec3 start = player.getEyePosition();
        Vec3 delta = player.getViewVector(1).scale(range);
        var hit = ProjectileUtil.getEntityHitResult(player, start, start.add(delta),
                player.getBoundingBox().expandTowards(delta).inflate(1), entity -> entity.isPickable() && entity != player, range * range);
        if (hit == null || !(hit.getEntity() instanceof Villager villager)
                || !player.hasLineOfSight(villager, net.minecraft.world.level.ClipContext.Block.COLLIDER,
                        net.minecraft.world.level.ClipContext.Fluid.NONE, range)) {
            runtime.gazes.remove(player.getUUID());
            return;
        }
        var previous = runtime.gazes.get(player.getUUID());
        int ticks = previous != null && previous.villager.equals(villager.getUUID()) ? previous.ticks + 1 : 1;
        runtime.gazes.put(player.getUUID(), new Gaze(villager.getUUID(), ticks));
        var village = Villages.get(level).at(villager.blockPosition(), 0).orElse(null);
        if (village == null) return;
        for (var entry : HumorData.memes.entrySet()) {
            var id = entry.getKey();
            if (!Humor.enabled(id)) continue;
            var steps = entry.getValue().steps;
            for (int i = 0; i < steps.size(); i++) {
                var step = steps.get(i);
                if (step.trigger() == Meme.Trigger.LOOK && step.lookTicks() == ticks && step.place(village)
                        && player.distanceToSqr(villager) <= step.range() * step.range()) {
                    apply(step, i, new Meme.Context(id, level, village, player, villager, null, villager.blockPosition(),
                            null, null, null), false);
                }
            }
        }
    }

    private static void pairs(ServerLevel level, Village village, List<ServerPlayer> players) {
        var nearby = players.stream().flatMap(player -> villagers(level, player.blockPosition(), 48).stream()).distinct()
                .sorted(Comparator.comparing(Villager::getUUID)).toList();
        for (var entry : HumorData.memes.entrySet()) {
            var id = entry.getKey();
            if (!Humor.enabled(id)) continue;
            var steps = entry.getValue().steps;
            for (int i = 0; i < steps.size(); i++) {
                var step = steps.get(i);
                if (step.trigger() != Meme.Trigger.VILLAGER_PAIR || !step.place(village)) continue;
                for (var speaker : nearby) {
                    if (!village.contains(speaker.blockPosition(), step.margin()) || speaker.isSleeping()
                            || partner(level, id, speaker) != null || !step.origin(speaker, step.origins())) continue;
                    for (var other : nearby) {
                        if (other == speaker || !village.contains(other.blockPosition(), step.margin())
                                || other.isSleeping() || !step.origin(other, step.otherOrigins())
                                || speaker.distanceToSqr(other) > step.range() * step.range()
                                || partner(level, id, other) != null) continue;
                        if (step.origins().equals(step.otherOrigins()) && speaker.getUUID().compareTo(other.getUUID()) > 0) continue;
                        if (apply(step, i, new Meme.Context(id, level, village, players.getFirst(), speaker, other, speaker.blockPosition(),
                                null, null, null), false)) break;
                    }
                }
            }
        }
    }

    static String pairKey(Villager one, Villager two) {
        var a = one.getUUID();
        var b = two.getUUID();
        return a.compareTo(b) < 0 ? a + "/" + b : b + "/" + a;
    }

    static void activatePair(Meme.Context context, int ticks) {
        if (context.speaker() == null || context.other() == null) return;
        var pairs = runtime(context.level()).pairs;
        long until = context.level().getGameTime() + ticks;
        pairs.put(new PairKey(context.rule(), context.speaker().getUUID()), new Pair(context.other().getUUID(), until));
        pairs.put(new PairKey(context.rule(), context.other().getUUID()), new Pair(context.speaker().getUUID(), until));
    }

    private static Villager partner(ServerLevel level, Identifier rule, Villager speaker) {
        var pair = runtime(level).pairs.get(new PairKey(rule, speaker.getUUID()));
        return pair != null && pair.until > level.getGameTime() && level.getEntity(pair.other) instanceof Villager other
                && other.isAlive() && other.distanceToSqr(speaker) <= 64 ? other : null;
    }

    static HumorTrades.Policy run(Meme.Trigger trigger, ServerLevel level, Village village, ServerPlayer player,
            Villager speaker, MerchantOffer offer) {
        return run(trigger, level, village, player, speaker, offer, level.getRandom().nextLong());
    }

    static HumorTrades.Policy run(Meme.Trigger trigger, ServerLevel level, Village village, ServerPlayer player,
            Villager speaker, MerchantOffer offer, long seed) {
        var policy = new HumorTrades.Policy();
        policy.seed = seed;
        if (village == null || !Humor.enabled()) return policy;
        for (var entry : HumorData.memes.entrySet()) {
            var id = entry.getKey();
            if (!Humor.enabled(id)) continue;
            var steps = entry.getValue().steps;
            for (int i = 0; i < steps.size(); i++) {
                var step = steps.get(i);
                if (step.trigger() != trigger || !step.place(village)) continue;
                apply(step, i, new Meme.Context(id, level, village, player, speaker, partner(level, id, speaker),
                        speaker.blockPosition(), null, offer, policy), false);
            }
        }
        return policy;
    }

    static boolean manual(Identifier id, ServerLevel level, Village village, ServerPlayer player, Villager speaker) {
        var meme = HumorData.memes.get(id);
        if (meme == null || !Humor.enabled(id)) return false;
        var other = speaker == null ? null : partner(level, id, speaker);
        for (int i = 0; i < meme.steps.size(); i++) {
            var step = meme.steps.get(i);
            var second = other;
            if (step.trigger() == Meme.Trigger.VILLAGER_PAIR) {
                if (speaker == null || other != null) continue;
                second = villagers(level, speaker.blockPosition(), step.range()).stream().filter(villager -> villager != speaker)
                        .min(Comparator.comparingDouble(speaker::distanceToSqr)).orElse(null);
                if (second == null) continue;
            }
            boolean trade = switch (step.trigger()) {
                case TRADE_OPEN, TRADE_RESULT, TRADE_COMPLETE, RESTOCK -> true;
                default -> false;
            };
            if (trade && speaker == null) continue;
            var policy = trade ? new HumorTrades.Policy() : null;
            if (trade) policy.seed = level.getRandom().nextLong();
            var offer = trade && !speaker.getOffers().isEmpty() ? speaker.getOffers().getFirst() : null;
            var context = new Meme.Context(id, level, village, player, speaker, second,
                    speaker == null ? player.blockPosition() : speaker.blockPosition(), null, offer, policy);
            if (!apply(step, i, context, true)) continue;
            if (trade) {
                for (var line : policy.lines) HumorSpeech.say(level, speaker, line.key(), line.ticks());
                if (step.trigger() == Meme.Trigger.TRADE_OPEN && offer != null) {
                    player.sendSystemMessage(Component.translatable("meme.regional_memes.command.price", policy.price(offer)));
                }
            }
            return true;
        }
        return false;
    }

    private static boolean apply(Meme.Step step, int index, Meme.Context context, boolean force) {
        var cooldowns = runtime(context.level()).cooldowns;
        var actor = context.scope(step.scope());
        var key = new Key(context.rule(), index, context.village().id(), actor == null ? "village" : actor);
        var once = step.once() == null ? null : context.scope(step.once());
        var onceKey = "once/" + index;
        long now = context.level().getGameTime();
        var holder = globalActor(context, step.scope());
        var historyKey = historyKey(context, "cooldown/" + index);
        if (global(step.scope())) now = context.level().getServer().overworld().getGameTime();
        long until = global(step.scope()) ? holder == null ? 0 : holder.getExistingData(Humor.MEME_HISTORY)
                .map(data -> data.getLongOr(historyKey, 0)).orElse(0L) : cooldowns.getOrDefault(key, 0L);
        if ((!force && (!step.actors(context) || until > now
                || step.once() != null && (once == null || remembered(context, onceKey, step.once()))))
                || !step.condition().test(context)) return false;
        if (!force && once != null) remember(context, onceKey, step.once(), true);
        if (!force && step.cooldown() > 0) {
            if (holder != null) holder.getData(Humor.MEME_HISTORY).putLong(historyKey, now + step.cooldown());
            else if (!global(step.scope())) cooldowns.put(key, now + step.cooldown());
        }
        step.effects().forEach(effect -> effect.accept(context));
        return true;
    }

    static void act(Meme.Context context, Meme.Target target, String type, int ticks) {
        var level = context.level();
        for (var villager : context.targets(target)) {
            switch (type) {
                case "angry" -> level.sendParticles(ParticleTypes.ANGRY_VILLAGER, villager.getX(), villager.getEyeY() + .25,
                        villager.getZ(), 4, .25, .15, .25, .05);
                case "face_player" -> {
                    if (context.player() != null) villager.getLookControl().setLookAt(context.player(), 60, 60);
                }
                case "jostle" -> {
                    var other = villager == context.speaker() ? context.other() : context.speaker();
                    if (other != null) {
                        villager.getLookControl().setLookAt(other, 60, 60);
                        var push = other.position().subtract(villager.position()).multiply(1, 0, 1).normalize().scale(.12);
                        villager.push(villager.distanceToSqr(other) < 1 ? push.scale(-1) : push);
                    }
                }
                case "fight_player" -> {
                    if (context.player() != null) runtime(level).fights.add(new Fight(context.rule(), villager.getUUID(),
                            context.player().getUUID(), level.getGameTime() + ticks));
                }
                case "walk_away" -> {
                    var other = villager == context.speaker() ? context.other() : context.speaker();
                    if (other == null && context.player() == null) continue;
                    var from = other == null ? context.player().position() : other.position();
                    walkAway(villager, from, ticks);
                }
            }
        }
    }

    static void walkAway(Villager villager, Vec3 from, int ticks) {
        var destination = LandRandomPos.getPosAway(villager, 6, 3, from);
        if (destination != null) walk(villager, BlockPos.containing(destination), .65F, ticks);
    }

    static void walk(Villager villager, BlockPos destination, float speed, int ticks) {
        villager.getBrain().setMemoryWithExpiry(MemoryModuleType.WALK_TARGET, new WalkTarget(destination, speed, 1), ticks);
        villager.getNavigation().moveTo(destination.getX() + .5, destination.getY(), destination.getZ() + .5, speed);
    }

    private static boolean fight(ServerLevel level, Fight fight) {
        if (level.getGameTime() >= fight.until || !Humor.enabled(fight.rule)
                || !(level.getEntity(fight.villager) instanceof Villager villager)
                || !(level.getEntity(fight.player) instanceof ServerPlayer player)
                || !villager.isAlive() || !eligible(player) || player.isCreative()
                || villager.distanceToSqr(player) > 144) return false;
        float remaining = player.getHealth() - player.getMaxHealth() / 2;
        if (remaining <= .01F) return false;
        villager.getLookControl().setLookAt(player, 60, 60);
        if (villager.distanceToSqr(player) > 4) villager.getNavigation().moveTo(player, .75);
        else player.hurtServer(level, level.damageSources().mobAttack(villager), Math.min(2, remaining));
        return true;
    }

    static void blockBreak(BreakBlockEvent event) {
        if (event.getLevel() instanceof ServerLevel level && event.getPlayer() instanceof ServerPlayer player
                && hasTrigger(Meme.Trigger.BREAK_BLOCK)) {
            runtime(level).broken.add(new Broken(player.getUUID(), event.getPos().immutable(), event.getState()));
        }
    }

    static void lockDoor(Meme.Context context, int ticks, int radius) {
        var level = context.level();
        var doors = BlockPos.betweenClosedStream(context.pos().offset(-radius, -radius, -radius),
                        context.pos().offset(radius, radius, radius))
                .filter(pos -> Decoration.loaded(level, pos) && level.getBlockState(pos).getBlock() instanceof DoorBlock)
                .map(BlockPos::immutable).min(Comparator.comparingDouble(pos -> pos.distSqr(context.pos())));
        doors.ifPresent(pos -> {
            var state = level.getBlockState(pos);
            var block = (DoorBlock) state.getBlock();
            block.setOpen(context.speaker(), level, state, pos, false);
            var base = state.getValue(DoorBlock.HALF) == DoubleBlockHalf.LOWER ? pos : pos.below();
            runtime(level).locks.put(base, new Lock(context.rule(), level.getGameTime() + ticks));
        });
    }

    public static boolean doorLocked(ServerLevel level, BlockPos pos, BlockState state) {
        var base = state.getValue(DoorBlock.HALF) == DoubleBlockHalf.LOWER ? pos : pos.below();
        var lock = runtime(level).locks.get(base);
        return lock != null && lock.until > level.getGameTime() && Humor.enabled(lock.rule);
    }

    static void door(PlayerInteractEvent.RightClickBlock event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var pos = event.getPos();
        var state = level.getBlockState(pos);
        if (state.getBlock() instanceof DoorBlock && doorLocked(level, pos, state)) {
            event.setCancellationResult(InteractionResult.SUCCESS_SERVER);
            event.setCanceled(true);
        }
    }

    private MemeEvents() {}
}
