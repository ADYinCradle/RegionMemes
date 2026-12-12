package dev.beatjapgun.industry.mixin;

import dev.beatjapgun.armory.RedesignItems;
import java.util.List;
import net.minecraft.world.inventory.EnchantmentMenu;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.EnchantmentInstance;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(EnchantmentMenu.class)
abstract class EnchantmentMenuMixin {
    // Use the book's offers for gold without changing the stack in the menu slot.
    @ModifyVariable(method = "slotsChanged", at = @At("STORE"), ordinal = 0)
    private ItemStack beatjapgun$goldOfferInput(ItemStack stack) {
        return stack.is(Items.GOLD_BLOCK) ? new ItemStack(Items.BOOK) : stack;
    }

    @ModifyVariable(method = "getEnchantmentList", at = @At("HEAD"), argsOnly = true)
    private ItemStack beatjapgun$goldEnchantmentInput(ItemStack stack) {
        return beatjapgun$goldOfferInput(stack);
    }

    @Redirect(method = "lambda$clickMenuButton$0", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/item/Item;applyEnchantments(Lnet/minecraft/world/item/ItemStack;Ljava/util/List;)Lnet/minecraft/world/item/ItemStack;"))
    private ItemStack beatjapgun$compressGold(Item item, ItemStack stack, List<EnchantmentInstance> enchantments) {
        return stack.is(Items.GOLD_BLOCK) ? RedesignItems.COMPRESSED_ENCHANTED_GOLD.toStack() : item.applyEnchantments(stack, enchantments);
    }
}
