package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.HumorTrades;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.trading.Merchant;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(MerchantMenu.class)
interface MerchantMenuMixin extends HumorTrades.MenuAccess {
    @Override
    @Accessor("trader")
    Merchant regionalMemes$trader();
}
