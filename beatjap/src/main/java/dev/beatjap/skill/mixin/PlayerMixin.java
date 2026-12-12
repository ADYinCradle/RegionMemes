package dev.beatjap.skill.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import dev.beatjap.skill.SkillProgress;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Player.class)
abstract class PlayerMixin {
    @Unique private int beatjap$stabTick = -1;

    // Change only the hit passed to the primary target. Sweep reuses the original base damage.
    @ModifyArg(method = "attack", index = 1, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/Entity;hurtOrSimulate(Lnet/minecraft/world/damagesource/DamageSource;F)Z"))
    private float beatjap$attack(float damage) {
        if (!((Object) this instanceof ServerPlayer player) || player.isAutoSpinAttack()) return damage;
        return damage + SkillProgress.meleeBonus(player) * player.getAttackStrengthScale(.5F);
    }

    @ModifyArg(method = "stabAttack", index = 1, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/Entity;hurtOrSimulate(Lnet/minecraft/world/damagesource/DamageSource;F)Z"))
    private float beatjap$stab(float damage, @Local(argsOnly = true) EquipmentSlot slot) {
        if (!((Object) this instanceof ServerPlayer player) || beatjap$stabTick == player.tickCount) return damage;
        // A thrust can contact multiple targets. Kinetic contacts use base damage without Strength.
        beatjap$stabTick = player.tickCount;
        if (player.isUsingItem() && player.getUsedItemHand().asEquipmentSlot() == slot)
            return damage + SkillProgress.flatMeleeBonus(player);
        return damage + SkillProgress.meleeBonus(player) * player.getAttackStrengthScale(.5F);
    }

    @Inject(method = "onAttack", at = @At("HEAD"))
    private void beatjap$endThrust(CallbackInfo callback) {
        beatjap$stabTick = -1;
    }
}
