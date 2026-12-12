package dev.beatjapgun.armor;

import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

final class PlateItem extends Item {
    final PlateTier tier;

    PlateItem(Properties properties, PlateTier tier) {
        super(properties);
        this.tier = tier;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity user) { return 24; }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        if (!ArmorPlates.hasRoom(player.getItemBySlot(EquipmentSlot.CHEST))) return InteractionResult.PASS;
        player.startUsingItem(hand);
        return InteractionResult.CONSUME;
    }

    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity user) {
        var chest = user.getItemBySlot(EquipmentSlot.CHEST);
        if (!level.isClientSide() && ArmorPlates.hasRoom(chest)) {
            ArmorPlates.install(chest, tier, stack);
            stack.consume(1, user);
            ArmorPlates.equipSound(user);
        }
        return stack;
    }
}
