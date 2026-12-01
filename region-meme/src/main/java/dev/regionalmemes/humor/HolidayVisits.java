package dev.regionalmemes.humor;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.UUIDUtil;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.memory.WalkTarget;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.Vec3;

final class HolidayVisits extends SavedData {
    private static final Identifier ANHUI = Humor.id("anhui");
    private static final String JOURNEY = "regional_memes:home_visit";
    private static final int WALK_TICKS = 300;
    private static final SavedDataType<HolidayVisits> TYPE = new SavedDataType<>(Humor.id("holiday_visits"),
            () -> new HolidayVisits(Map.of()), Codec.unboundedMap(UUIDUtil.STRING_CODEC, Away.CODEC)
                    .xmap(HolidayVisits::new, visits -> visits.away));

    private record Away(Identifier rule, long returnDay, BlockPos origin, CompoundTag villager) {
        private static final Codec<Away> CODEC = RecordCodecBuilder.create(i -> i.group(
                Identifier.CODEC.fieldOf("rule").forGetter(Away::rule),
                Codec.LONG.fieldOf("return_day").forGetter(Away::returnDay),
                BlockPos.CODEC.fieldOf("origin").forGetter(Away::origin),
                CompoundTag.CODEC.fieldOf("villager").forGetter(Away::villager)
        ).apply(i, Away::new));
    }

    private final Map<UUID, Away> away;
    private long nextRestore;

    private HolidayVisits(Map<UUID, Away> away) { this.away = new HashMap<>(away); }

    private static HolidayVisits data(ServerLevel level) { return level.getDataStorage().computeIfAbsent(TYPE); }

    static void depart(Meme.Context context) {
        var villager = context.speaker();
        if (villager == null || villager.isTrading() || villager.isSleeping() || villager.isPassenger() || villager.isVehicle()) return;
        var level = context.level();
        long day = MemeEvents.day(level);
        var village = context.village();
        var routeKey = context.rule().withSuffix("/holiday_route");
        var route = village.state(routeKey);
        if (route.getLongOr("day", Long.MIN_VALUE) != day) {
            route = new CompoundTag();
            route.putLong("day", day);
            var home = Villages.get(level).list().stream().filter(place -> place.region().equals(ANHUI)
                            && place.tier() == Region.Tier.RURAL)
                    .min(Comparator.comparingDouble(place -> place.center().distSqr(village.center())));
            if (home.isPresent()) route.putLong("home", home.get().center().asLong());
            village.setState(routeKey, route);
        }
        var origin = villager.blockPosition();
        var home = route.getLong("home");
        if (home.isEmpty() || villager.isNoAi()) {
            hide(level, villager, context.rule(), day + 1, origin);
            return;
        }
        var journey = new CompoundTag();
        journey.putString("rule", context.rule().toString());
        journey.putLong("origin", origin.asLong());
        journey.putLong("home", home.get());
        journey.putLong("until", level.getGameTime() + WALK_TICKS);
        journey.putLong("return_day", day + 1);
        villager.getPersistentData().put(JOURNEY, journey);
        travel(level, villager);
    }

    static boolean travel(ServerLevel level, Villager villager) {
        var journey = villager.getPersistentData().getCompound(JOURNEY).orElse(null);
        if (journey == null) return false;
        var rule = Identifier.parse(journey.getStringOr("rule", "regional_memes:r13"));
        long returnDay = journey.getLongOr("return_day", 0);
        var origin = BlockPos.of(journey.getLongOr("origin", villager.blockPosition().asLong()));
        if (MemeEvents.day(level) >= returnDay || !enabled(rule)) {
            villager.getPersistentData().remove(JOURNEY);
            villager.getBrain().eraseMemory(MemoryModuleType.WALK_TARGET);
            villager.getNavigation().stop();
            if (!placeBack(level, villager, origin)) hide(level, villager, rule, returnDay, origin);
            return true;
        }
        var home = BlockPos.of(journey.getLongOr("home", 0));
        double distance = Vec3.atCenterOf(home).subtract(villager.position()).horizontalDistanceSqr();
        if (distance < 8 * 8) journey.putBoolean("arrived", true);
        if (journey.getBooleanOr("arrived", false) && distance < 12 * 12) return true;
        if (!journey.getBooleanOr("arrived", false) && level.getGameTime() >= journey.getLongOr("until", 0)) {
            hide(level, villager, rule, returnDay, origin);
            return true;
        }
        if (!villager.isSleeping() && !villager.isTrading()) {
            var next = DefaultRandomPos.getPosTowards(villager, 12, 4,
                    Vec3.atCenterOf(home).with(net.minecraft.core.Direction.Axis.Y, villager.getY()), Math.PI / 4);
            if (distance <= 24 * 24 && Decoration.loaded(level, home)) {
                var surface = home.atY(level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, home.getX(), home.getZ()));
                next = Vec3.atBottomCenterOf(surface);
            }
            if (next != null && Decoration.loaded(level, BlockPos.containing(next))) {
                villager.getBrain().setMemory(MemoryModuleType.WALK_TARGET, new WalkTarget(next, .55F, 2));
            }
        }
        return true;
    }

    private static void hide(ServerLevel level, Villager villager, Identifier rule, long returnDay, BlockPos origin) {
        villager.getPersistentData().remove(JOURNEY);
        if (villager.isSleeping()) villager.stopSleeping();
        villager.setTradingPlayer(null);
        var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
        villager.saveWithoutId(output);
        var visits = data(level);
        visits.away.put(villager.getUUID(), new Away(rule, returnDay, origin, output.buildResult()));
        visits.setDirty();
        villager.discard();
    }

    static void restore(ServerLevel level) {
        var visits = data(level);
        long now = level.getGameTime();
        if (visits.away.isEmpty() || now < visits.nextRestore) return;
        visits.nextRestore = now + 100;
        long day = MemeEvents.day(level);
        if (visits.away.entrySet().removeIf(entry -> {
            var away = entry.getValue();
            if (day < away.returnDay && enabled(away.rule)
                    || !level.isPositionTickingWithEntitiesLoaded(ChunkPos.containing(away.origin).pack())) return false;
            if (level.getEntity(entry.getKey()) != null) return true;
            var villager = EntityTypes.VILLAGER.create(level, EntitySpawnReason.LOAD);
            if (villager == null) return false;
            villager.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), away.villager));
            return placeBack(level, villager, away.origin) && level.addWithUUID(villager);
        })) visits.setDirty();
    }

    private static boolean placeBack(ServerLevel level, Villager villager, BlockPos origin) {
        var before = villager.position();
        for (var pos : BlockPos.withinManhattan(origin, 2)) {
            if (!Decoration.loaded(level, pos) || !level.getWorldBorder().isWithinBounds(pos)
                    || !level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), Direction.UP)) continue;
            var center = Vec3.atBottomCenterOf(pos);
            if (!level.noCollision(villager, villager.getBoundingBox().move(center.subtract(before)))) continue;
            if (villager.isSleeping()) villager.stopSleeping();
            villager.setTradingPlayer(null);
            villager.setPos(center);
            return true;
        }
        return false;
    }

    private static boolean enabled(Identifier rule) { return Humor.enabled(rule) && HumorData.memes.containsKey(rule); }
}
