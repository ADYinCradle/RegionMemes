package dev.beatjap.skill;

import dev.beatjap.Beatjap;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

public final class SkillAttributes {
    private static final Identifier HEALTH = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "skill_health");
    private static final Identifier SPEED = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "skill_speed");
    private static final Identifier HEALTH_BOOST = Identifier.withDefaultNamespace("effect.health_boost");
    private static final Identifier SWIFTNESS = Identifier.withDefaultNamespace("effect.speed");

    private SkillAttributes() {}

    public static void effectChanged(ServerPlayer player) {
        if (player.hasData(Skills.PROGRESS)) refresh(player);
    }

    static void refresh(ServerPlayer player) {
        var data = SkillProgress.get(player);
        var health = player.getAttribute(Attributes.MAX_HEALTH);
        var boost = health.getModifier(HEALTH_BOOST);
        double extra = data.bonus(Skill.HEALTH) - (boost == null ? 0 : boost.amount());
        var previous = health.getModifier(HEALTH);
        if (extra <= 0) {
            health.removeModifier(HEALTH);
        } else if (previous == null || previous.amount() != extra) {
            // Saved with the attribute so loading health above 20 cannot clamp it before login.
            health.addOrReplacePermanentModifier(new AttributeModifier(HEALTH, extra, AttributeModifier.Operation.ADD_VALUE));
        }
        if (player.getHealth() > player.getMaxHealth()) player.setHealth(player.getMaxHealth());
        updateSpeed(player, data.bonus(Skill.SPEED));
    }

    static void tick(PlayerTickEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            int speed = SkillProgress.get(player).bonus(Skill.SPEED);
            if (speed > 0) updateSpeed(player, speed);
        }
    }

    private static void updateSpeed(ServerPlayer player, int percent) {
        var speed = player.getAttribute(Attributes.MOVEMENT_SPEED);
        var effect = speed.getModifier(SWIFTNESS);
        double vanilla = effect == null ? 0 : effect.amount();
        if (percent / 100.0 <= vanilla || player.isPassenger() || player.getAbilities().flying
                || player.isFallFlying() || player.isInWater() || player.isInLava()) {
            speed.removeModifier(SPEED);
            return;
        }
        double extra = (1 + percent / 100.0) / (1 + vanilla) - 1;
        var previous = speed.getModifier(SPEED);
        if (previous == null || previous.amount() != extra) {
            speed.addOrUpdateTransientModifier(new AttributeModifier(SPEED, extra, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    static void reduceDamage(LivingDamageEvent.Pre event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) return;
        int reduction = SkillProgress.get(player).bonus(Skill.RESISTANCE);
        if (reduction == 0 || event.getSource().is(DamageTypeTags.BYPASSES_RESISTANCE)
                || event.getSource().is(DamageTypeTags.BYPASSES_EFFECTS)) return;
        // Armor and Resistance have already applied. Only cover the difference.
        var resistance = player.getEffect(MobEffects.RESISTANCE);
        int vanilla = resistance == null ? 0 : (resistance.getAmplifier() + 1) * 20;
        if (reduction > vanilla) {
            event.setNewDamage(event.getNewDamage() * ((100F - reduction) / (100 - vanilla)));
        }
    }
}
