package dev.regionalmemes.humor;

import java.util.Comparator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.QuartPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BiomeTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.level.levelgen.Heightmap;

final class FujianTravel {
    private static final net.minecraft.resources.Identifier INCOMING = Humor.id("state/fujian_arrivals");
    private static final net.minecraft.resources.Identifier NIGHT = Humor.id("state/fujian_departures");
    private static final net.minecraft.resources.Identifier COAST = Humor.id("state/coast");
    private static final String ASSIGNED = "regional_memes:putian_cleric_assigned";
    private static final String LEAVES_AT = "regional_memes:fujian_leaves_at";
    private static final String LEAVES_DAY = "regional_memes:fujian_leaves_day";

    static void register() {
        Meme.registerConfigured(Humor.id("putian_cleric_origin"), json -> {
            double chance = json.number("chance", .3, 0, 1);
            return context -> assignCleric(context, chance);
        });
        Meme.registerConfigured(Humor.id("fujian_departure"), json -> {
            double chance = json.number("chance", .05, 0, 1);
            int days = json.integer("days", 3, 1, 365);
            String line = json.string("line");
            return context -> depart(context, chance, days, line);
        });
    }

    private static void assignCleric(Meme.Context context, double chance) {
        var cleric = context.speaker();
        if (cleric == null || cleric.getPersistentData().getBooleanOr(ASSIGNED, false)) return;
        var putian = Humor.id("putian");
        if (context.level().getRandom().nextDouble() < chance) {
            Humor.setOrigin(cleric, new Humor.Origin(putian, true));
        } else if (Humor.origin(cleric).filter(origin -> origin.region().equals(putian)).isPresent()) {
            var fujian = Humor.id("fujian");
            Humor.setOrigin(cleric, new Humor.Origin(fujian, !fujian.equals(context.village().region())));
        }
        cleric.getPersistentData().putBoolean(ASSIGNED, true);
    }

    private static void depart(Meme.Context context, double chance, int days, String line) {
        var level = context.level();
        var source = context.village();
        var villager = context.speaker();
        if (villager == null || !villager.isAlive()) return;
        var data = villager.getPersistentData();
        long day = MemeEvents.day(level);
        long leaveAt = data.getLongOr(LEAVES_AT, 0);
        if (leaveAt > 0) {
            if (level.getGameTime() < leaveAt) return;
            long plannedDay = data.getLongOr(LEAVES_DAY, Long.MIN_VALUE);
            data.remove(LEAVES_AT);
            data.remove(LEAVES_DAY);
            if (plannedDay == day && canLeave(context)) travel(context, days, day);
            return;
        }
        if (!canLeave(context)) return;
        var attempts = source.state(NIGHT);
        if (attempts.getLongOr("last", Long.MIN_VALUE) >= day) return;
        attempts.putLong("last", day);
        source.setState(NIGHT, attempts);
        if (level.getRandom().nextDouble() >= chance) return;
        if (villager.isSleeping()) villager.stopSleeping();
        HumorSpeech.say(level, villager, line, 80);
        data.putLong(LEAVES_AT, level.getGameTime() + 80);
        data.putLong(LEAVES_DAY, day);
    }

    private static boolean canLeave(Meme.Context context) {
        var villager = context.speaker();
        return !villager.isBaby() && !villager.isTrading() && !villager.hasCustomName() && !villager.isNoAi()
                && !villager.isLeashed() && !villager.isPassenger() && !villager.isVehicle() && !TradeHumor.pendingSwap(villager);
    }

    private static void travel(Meme.Context context, int days, long day) {
        var level = context.level();
        var source = context.village();
        var villager = context.speaker();
        var destination = Villages.get(level).list().stream().filter(village -> village != source)
                .sorted(Comparator.comparingDouble(village -> village.center().distSqr(source.center())))
                .filter(village -> coastal(level, village)).findFirst().orElse(source);
        var arrivals = destination.state(INCOMING);
        if (arrivals.keySet().size() >= 8) return;
        if (villager.isSleeping()) villager.stopSleeping();
        TradeHumor.releasePois(villager);
        villager.getBrain().eraseMemory(MemoryModuleType.WALK_TARGET);
        var record = new CompoundTag();
        record.put("villager", TradeHumor.save(level, villager));
        record.putLong("arrival", day + days);
        arrivals.put(villager.getStringUUID(), record);
        destination.setState(INCOMING, arrivals);
        villager.discard();
    }

    private static boolean coastal(ServerLevel level, Village village) {
        var state = village.state(COAST);
        if (state.contains("coastal")) return state.getBooleanOr("coastal", false);
        var center = village.center();
        boolean coastal = false;
        search:
        for (int x = -64; x <= 64; x += 16) {
            for (int z = -64; z <= 64; z += 16) {
                if (x * x + z * z > 64 * 64) continue;
                var biome = level.getUncachedNoiseBiome(QuartPos.fromBlock(center.getX() + x),
                        QuartPos.fromBlock(level.getSeaLevel()), QuartPos.fromBlock(center.getZ() + z));
                if (biome.is(BiomeTags.IS_OCEAN) || biome.is(BiomeTags.IS_BEACH)) {
                    coastal = true;
                    break search;
                }
            }
        }
        state.putBoolean("coastal", coastal);
        village.setState(COAST, state);
        return coastal;
    }

    static void arrive(ServerLevel level, Village village) {
        var arrivals = village.state(INCOMING);
        if (arrivals.isEmpty() || !Decoration.loaded(level, village.center())) return;
        long day = MemeEvents.day(level);
        boolean changed = false;
        for (String key : arrivals.keySet().stream().sorted().toList()) {
            var record = arrivals.getCompoundOrEmpty(key);
            if (record.getLongOr("arrival", Long.MAX_VALUE) > day) continue;
            var center = village.center();
            var pos = center.atY(level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, center.getX(), center.getZ()));
            var feet = TradeHumor.standingSpot(level, pos, 7);
            if (feet == null) break;
            var villager = TradeHumor.restore(level, record.getCompoundOrEmpty("villager"));
            if (villager == null) break;
            Entity existing = level.getEntity(villager.getUUID());
            if (existing == null) {
                villager.snapTo(feet, 0, 0);
                if (!level.addFreshEntity(villager)) break;
            }
            arrivals.remove(key);
            changed = true;
            break;
        }
        if (changed) village.setState(INCOMING, arrivals);
    }

    private FujianTravel() {}
}
