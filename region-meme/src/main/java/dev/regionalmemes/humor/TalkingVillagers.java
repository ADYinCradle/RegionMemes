package dev.regionalmemes.humor;

import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.memory.WalkTarget;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.schedule.Activity;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;

final class TalkingVillagers {
    private static final String ERRAND = "regional_memes:r07_due";
    private static final String CHILDHOOD = "regional_memes:r13_age_selected";
    private static final Map<Village, Meeting> MEETINGS = new WeakHashMap<>();

    private record Meeting(BlockPos lectern, long until) {}

    static void register() {
        Meme.registerSpecial(Humor.id("take_errand"), TalkingVillagers::takeErrand);
        Meme.registerSpecial(Humor.id("answer_errand"), TalkingVillagers::answerErrand);
        Meme.registerSpecial(Humor.id("gather_at_lectern"), TalkingVillagers::gather);
        Meme.registerSpecial(Humor.id("rural_ages"), TalkingVillagers::ruralAges);
        Meme.registerSpecial(Humor.id("migrant_role"), Humor::refreshMigrantRole);
        Meme.registerSpecial(Humor.id("visit_home"), HolidayVisits::depart);
    }

    private static void takeErrand(Meme.Context context) {
        var villager = context.speaker();
        var player = context.player();
        if (villager == null || player == null || player.getMainHandItem().isEmpty()) return;
        context.consumeInteraction();
        var data = villager.getPersistentData();
        long now = context.level().getGameTime();
        if (data.getLongOr(ERRAND, 0) > now) {
            HumorSpeech.say(context.level(), villager, "meme.regional_memes.r07.pending", 60);
            return;
        }
        answerErrand(context);
        player.getMainHandItem().shrink(1);
        data.putLong(ERRAND, now + MemeEvents.DAY);
        HumorSpeech.say(context.level(), villager, "meme.regional_memes.r07.promise", 60);
    }

    private static void answerErrand(Meme.Context context) {
        var villager = context.speaker();
        if (villager == null || villager.isSleeping()) return;
        var data = villager.getPersistentData();
        long due = data.getLongOr(ERRAND, 0);
        if (due == 0 || due > context.level().getGameTime()) return;
        data.remove(ERRAND);
        HumorSpeech.say(context.level(), villager, "meme.regional_memes.r07.failure", 80);
    }

    private static void gather(Meme.Context context) {
        var villager = context.speaker();
        if (villager == null || villager.isNoAi() || villager.isSleeping() || villager.isTrading()
                || villager.getBrain().isActive(Activity.PANIC) || MemeEvents.isFollowing(context.level(), villager)) return;
        var level = context.level();
        var village = context.village();
        long now = level.getGameTime();
        var meeting = MEETINGS.get(village);
        if (meeting == null || meeting.until <= now) {
            var center = village.center();
            var lectern = level.getPoiManager().findClosest(type -> type.is(PoiTypes.LIBRARIAN),
                    pos -> village.contains(pos, 0) && Decoration.loaded(level, pos) && level.getBlockState(pos).is(Blocks.LECTERN),
                    center, 48, PoiManager.Occupancy.ANY).orElse(null);
            if (lectern == null) lectern = placeLectern(context);
            meeting = new Meeting(lectern, now + 100);
            MEETINGS.put(village, meeting);
        }
        var lectern = meeting.lectern;
        if (lectern == null || !Decoration.loaded(level, lectern) || !level.getBlockState(lectern).is(Blocks.LECTERN)
                || villager.blockPosition().distSqr(lectern) > 48 * 48) return;
        if (villager.blockPosition().distSqr(lectern) > 9) {
            villager.getBrain().setMemory(MemoryModuleType.WALK_TARGET, new WalkTarget(lectern, .45F, 2));
        }
    }

    private static BlockPos placeLectern(Meme.Context context) {
        var village = context.village();
        var stateKey = context.rule().withSuffix("/lectern");
        var state = village.state(stateKey);
        if (state.getBooleanOr("placed", false)) return null;
        var level = context.level();
        var center = level.getPoiManager().findClosest(type -> type.is(PoiTypes.MEETING),
                pos -> village.contains(pos, 0) && Decoration.loaded(level, pos), village.center(), 48, PoiManager.Occupancy.ANY)
                .orElse(village.center());
        for (var offset : BlockPos.withinManhattan(center, 6)) {
            if (offset.getY() != center.getY() || !village.contains(offset, 0) || !Decoration.loaded(level, offset)) continue;
            var pos = offset.atY(level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, offset.getX(), offset.getZ()));
            var floor = level.getBlockState(pos.below());
            if (!level.isEmptyBlock(pos) || !level.isEmptyBlock(pos.above()) || floor.is(Blocks.DIRT_PATH)
                    || !floor.isFaceSturdy(level, pos.below(), Direction.UP)) continue;
            if (level.setBlock(pos, Blocks.LECTERN.defaultBlockState(), Block.UPDATE_ALL)) {
                state.putBoolean("placed", true);
                village.setState(stateKey, state);
                return pos;
            }
        }
        return null;
    }

    private static void ruralAges(Meme.Context context) {
        var villager = context.speaker();
        if (villager == null) return;
        var data = villager.getPersistentData();
        if (!data.getBooleanOr(CHILDHOOD, false)) {
            data.putBoolean(CHILDHOOD, true);
            if (!villager.isBaby() && villager.getVillagerXp() == 0 && (villager.getUUID().getLeastSignificantBits() & 1) == 0) {
                villager.setAge(-24000);
            }
        }
        if (!villager.isBaby()) villager.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 60, 2, false, false, false));
    }

    private TalkingVillagers() {}
}
