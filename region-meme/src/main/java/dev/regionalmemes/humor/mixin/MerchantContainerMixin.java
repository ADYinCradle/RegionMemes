package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.HumorTrades;
import net.minecraft.world.inventory.MerchantContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.trading.Merchant;
import net.minecraft.world.item.trading.MerchantOffer;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(MerchantContainer.class)
abstract class MerchantContainerMixin {
    @Shadow @Final private Merchant merchant;

    @Redirect(method = "updateSellItem", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/item/trading/MerchantOffer;assemble()Lnet/minecraft/world/item/ItemStack;"))
    private ItemStack regionalMemes$result(MerchantOffer offer) {
        return HumorTrades.assemble(merchant, offer);
    }
}
