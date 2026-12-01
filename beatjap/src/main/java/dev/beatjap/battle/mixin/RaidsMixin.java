package dev.beatjap.battle.mixin;

import dev.beatjap.battle.BattleConfig;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.world.entity.raid.Raids;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Raids.class)
abstract class RaidsMixin {
    @Inject(method = "createOrExtendRaid", at = @At("HEAD"), cancellable = true)
    private void beatjap$gateRaid(ServerPlayer player, BlockPos pos, CallbackInfoReturnable<Raid> callback) {
        if (!BattleConfig.allowsVanillaRaids()) {
            callback.setReturnValue(null);
        }
    }
}
