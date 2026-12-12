package dev.beatjapgun.melee;

import dev.beatjapgun.compat.SkillLink;
import dev.beatjapgun.industry.FittingStats;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.event.entity.living.LivingShieldBlockEvent;

public final class BayonetStrike extends DamageSource {
    private ItemStack shield = ItemStack.EMPTY;

    private BayonetStrike(Player player) {
        // Keep player credit and facing, without inheriting the main hand's weapon or axe cooldown.
        super(player.damageSources().playerAttack(player).typeHolder(), null, player, player.position());
    }

    static void onBlock(LivingShieldBlockEvent event) {
        if (event.getDamageSource() instanceof BayonetStrike strike && event.getBlocked() && event.getBlockedDamage() > 0)
            strike.shield = event.getEntity().getUseItem();
    }

    public static void hit(ServerLevel level, Player player, Entity target, FittingStats.Bayonet blade, boolean braced) {
        var source = new BayonetStrike(player);
        var motion = target.getDeltaMovement();
        boolean disable = blade.star() && player.isSprinting() && !braced;
        float damage = blade.damage() + SkillLink.flatMeleeBonus(player);
        if (target.hurtServer(level, source, damage) && blade.bonusKnockback() > 0)
            player.causeExtraKnockback(target, blade.bonusKnockback() * .5F, motion, source, damage, true);
        if (disable && !source.shield.isEmpty())
            source.shield.get(DataComponents.BLOCKS_ATTACKS).disable(level, (LivingEntity) target, MeleeConfig.shieldSeconds(), source.shield);
    }
}
