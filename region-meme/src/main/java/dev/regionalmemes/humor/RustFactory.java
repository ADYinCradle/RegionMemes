package dev.regionalmemes.humor;

import java.util.Comparator;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignTextSlot;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

final class RustFactory {
    private static final net.minecraft.resources.Identifier RULE = Humor.id("r05");
    private static final net.minecraft.resources.Identifier STATE = Humor.id("state/r05_factory");
    private static final String DIRECTOR = "regional_memes:factory_director";
    private static final String DEPARTS = "regional_memes:factory_closure_day";
    private static final String OPEN_SIGN = "meme.regional_memes.r05.investment";

    static void register() {
        Meme.registerSpecial(Humor.id("staff_factory"), RustFactory::staff);
        Meme.registerCondition(Humor.id("factory_director"), context -> {
            var villager = context.speaker();
            if (villager == null || !director(villager)) return false;
            var state = context.village().state(STATE);
            return !state.contains("closure_day") && state.getStringOr("director", "").equals(villager.getStringUUID());
        });
        Meme.registerConfigured(Humor.id("invest_in_factory"), json -> {
            int days = json.integer("days", 3, 1, 365);
            return context -> invest(context, days);
        });
    }

    static boolean director(Villager villager) { return villager.getPersistentData().getBooleanOr(DIRECTOR, false); }

    private static void staff(Meme.Context context) {
        var village = context.village();
        var level = context.level();
        var placement = village.state(RULE.withPrefix("decoration/"));
        if (!placement.contains("origin")) return;
        var origin = BlockPos.of(placement.getLongOr("origin", 0));
        var size = BlockPos.of(placement.getLongOr("size", 0));
        var previous = village.state(STATE);
        var state = previous.copy();
        if (!state.contains("director")) {
            var bounds = village.bounds();
            var box = new AABB(bounds.minX(), bounds.minY() - 8, bounds.minZ(), bounds.maxX() + 1,
                    bounds.maxY() + 9, bounds.maxZ() + 1);
            level.getEntitiesOfClass(Villager.class, box, villager -> villager.isAlive() && !villager.isBaby()
                    && !villager.isTrading() && !villager.hasCustomName() && !director(villager)
                    && !villager.getVillagerData().profession().is(VillagerProfession.NONE)
                    && !villager.getVillagerData().profession().is(VillagerProfession.NITWIT)).stream()
                    .min(Comparator.comparingDouble(villager -> villager.distanceToSqr(Vec3.atCenterOf(origin))))
                    .ifPresent(villager -> {
                        villager.getPersistentData().putBoolean(DIRECTOR, true);
                        villager.setCustomName(Component.translatable("meme.regional_memes.r05.mayor"));
                        state.putString("director", villager.getStringUUID());
                    });
        }
        var front = origin.offset(0, 1, size.getZ() - 1);
        var sign = front.offset(size.getX() / 2, 0, 0);
        if (!state.getBooleanOr("sign", false) && TradeHumor.placeSign(level, sign, OPEN_SIGN)) state.putBoolean("sign", true);
        int initial = state.getIntOr("staff", 0);
        boolean closed = state.contains("closure_day") && MemeEvents.day(level) >= state.getLongOr("closure_day", Long.MAX_VALUE);
        int target = closed ? 4 + state.getIntOr("layoffs", 2) : 4;
        int count = initial;
        while (count < target) {
            int x = count % 2 == 0 ? size.getX() / 2 - 1 - count / 2 : size.getX() / 2 + 1 + count / 2;
            var pos = front.offset(x, 0, 0);
            if (!TradeHumor.standing(level, pos)) break;
            var worker = EntityTypes.VILLAGER.spawn(level, pos, EntitySpawnReason.COMMAND);
            if (worker == null) break;
            worker.setNoAi(true);
            worker.setPersistenceRequired();
            count++;
            if (closed && count == target) HumorSpeech.say(level, worker, "meme.regional_memes.r05.layoff", 100);
        }
        if (count != initial) state.putInt("staff", count);
        if (closed && !state.getBooleanOr("closed_sign", false) && Decoration.loaded(level, sign)) {
            if (level.getBlockEntity(sign) instanceof SignBlockEntity existing
                    && existing.getText(SignTextSlot.FRONT).getMessages(false).getFirst().equals(Component.translatable(OPEN_SIGN))) {
                TradeHumor.writeSign(level, sign, "meme.regional_memes.r05.closed");
            }
            state.putBoolean("closed_sign", true);
        }
        if (!state.equals(previous)) village.setState(STATE, state);
    }

    private static void invest(Meme.Context context, int days) {
        var state = context.village().state(STATE);
        if (state.contains("closure_day") || context.speaker() == null) return;
        long due = MemeEvents.day(context.level()) + days;
        state.putLong("closure_day", due);
        state.putInt("layoffs", 2 + context.level().getRandom().nextInt(2));
        context.village().setState(STATE, state);
        context.speaker().getPersistentData().putLong(DEPARTS, due);
    }

    static void finishDirector(ServerLevel level, Villager villager) {
        long due = villager.getPersistentData().getLongOr(DEPARTS, Long.MAX_VALUE);
        if (due == Long.MAX_VALUE || !Humor.enabled(RULE) || MemeEvents.day(level) < due
                || villager.isVehicle() || villager.isPassenger() || villager.isLeashed()) return;
        if (villager.getTradingPlayer() instanceof net.minecraft.server.level.ServerPlayer player) player.closeContainer();
        if (villager.isSleeping()) villager.stopSleeping();
        TradeHumor.releasePois(villager);
        villager.discard();
    }

    private RustFactory() {}
}
