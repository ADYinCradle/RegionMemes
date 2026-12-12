package dev.beatjapgun.industry.mixin;

import dev.beatjapgun.armor.ArmorPlates;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AnvilMenu;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(AnvilMenu.class)
abstract class AnvilMenuMixin {
    // Vanilla rejects every zero-level result, even in creative mode.
    @Inject(method = "mayPickup", at = @At("HEAD"), cancellable = true)
    private void beatjapgun$takePlateResult(Player player, boolean hasItem, CallbackInfoReturnable<Boolean> result) {
        var menu = (AnvilMenu) (Object) this;
        if (hasItem && menu.getCost() == 0 && ArmorPlates.isPlateResult(menu)) result.setReturnValue(true);
    }
}
