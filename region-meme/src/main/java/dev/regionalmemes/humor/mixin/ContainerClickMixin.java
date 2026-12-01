package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.ZhumadianChest;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerInput;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(AbstractContainerMenu.class)
abstract class ContainerClickMixin {
    @Shadow private void doClick(int slot, int button, ContainerInput input, Player player) { throw new AssertionError(); }

    @Redirect(method = "clicked", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/inventory/AbstractContainerMenu;doClick(IILnet/minecraft/world/inventory/ContainerInput;Lnet/minecraft/world/entity/player/Player;)V"))
    private void regionalMemes$click(AbstractContainerMenu menu, int slot, int button, ContainerInput input, Player player) {
        ZhumadianChest.onClick(menu, player, () -> doClick(slot, button, input, player));
    }
}
