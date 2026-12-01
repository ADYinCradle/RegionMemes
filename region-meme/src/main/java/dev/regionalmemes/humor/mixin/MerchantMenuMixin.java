package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.HumorTrades;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.trading.Merchant;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(MerchantMenu.class)
abstract class MerchantMenuMixin implements HumorTrades.MenuAccess {
    @Shadow @Final private Merchant trader;

    @Override
    public Merchant regionalMemes$trader() { return trader; }

    @Inject(method = "setSelectionHint", at = @At("TAIL"))
    private void regionalMemes$select(int index, CallbackInfo info) {
        HumorTrades.select(trader, index);
    }

    @Redirect(method = "playTradeSound", at = @At(value = "FIELD",
            target = "Lnet/minecraft/world/inventory/MerchantMenu;trader:Lnet/minecraft/world/item/trading/Merchant;"))
    private Merchant regionalMemes$soundSource(MerchantMenu menu) {
        return HumorTrades.soundSource(trader);
    }
}
