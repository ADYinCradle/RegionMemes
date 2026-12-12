package dev.beatjapgun.emplaced.suppression;

import dev.beatjapgun.compat.SkillLink;
import java.util.ArrayDeque;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import org.jspecify.annotations.Nullable;

final class SuppressionState {
    private final ArrayDeque<Long> passes = new ArrayDeque<>();
    private final ArrayDeque<Long> close = new ArrayDeque<>();
    private long nextNausea;
    private @Nullable Vec3 source;
    private boolean heavy;
    private int blastGrade;

    void record(long now, Vec3 point, boolean burst, boolean strong) {
        if (burst) {
            boolean enough = count(passes, now);
            strong = strong && count(close, now);
            if (!enough) return;
        } else blastGrade = Math.max(blastGrade, strong ? 2 : 1);
        if (source == null || strong && !heavy) {
            source = point;
            heavy = strong;
        }
    }

    // Only the last N passes can affect the next threshold crossing.
    private static boolean count(ArrayDeque<Long> times, long now) {
        int needed = SuppressionConfig.PASSES.get();
        times.addLast(now);
        while (times.size() > needed) times.removeFirst();
        return times.size() == needed && now - times.getFirst() < SuppressionConfig.WINDOW.get();
    }

    boolean finish(LivingEntity target, long now) {
        if (source != null) {
            double scale = target instanceof Player player ? SkillLink.suppressionDurationMultiplier(player) : 1;
            boolean immuneToLight = scale <= .05;
            if (heavy || !immuneToLight) {
                int duration = (heavy ? SuppressionConfig.HEAVY_NAUSEA : SuppressionConfig.LIGHT_NAUSEA).get();
                boolean applied = now >= nextNausea && refresh(target, MobEffects.NAUSEA, duration, scale);
                if (applied) nextNausea = now + SuppressionConfig.COOLDOWN.get();
                if (heavy) refresh(target, MobEffects.BLINDNESS, SuppressionConfig.BLINDNESS.get(), scale);
                NeoForge.EVENT_BUS.post(new SuppressionEvent(target, source, heavy, applied));
            }
            // A heavy burst must not promote a simultaneous light blast.
            if (blastGrade > (immuneToLight ? 1 : 0) && target instanceof ServerPlayer player)
                Tinnitus.send(player, blastGrade == 2, scale);
            source = null;
            blastGrade = 0;
        }
        return now >= nextNausea && (passes.isEmpty() || now - passes.getLast() >= SuppressionConfig.WINDOW.get());
    }

    private static boolean refresh(LivingEntity target, Holder<MobEffect> effect, int ticks, double scale) {
        int duration = (int) Math.ceil(ticks * scale);
        var active = target.getEffect(effect);
        if (active != null && (active.isInfiniteDuration() || active.getDuration() >= duration)) return false;
        return target.addEffect(new MobEffectInstance(effect, duration, 0, false, false, true));
    }
}
