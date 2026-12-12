package dev.beatjapgun.power;

import dev.beatjapgun.industry.SteelFurnaceBlockEntity;
import dev.beatjapgun.power.io.MachineIO;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

public final class WrenchItem extends Item {
    private final Map<LivingEntity, BlockEntity> repairs = new WeakHashMap<>();

    public WrenchItem(Properties properties) { super(properties.stacksTo(1)); }

    @Override public void appendHoverText(ItemStack stack, TooltipContext context, TooltipDisplay display,
            Consumer<Component> text, TooltipFlag flag) {
        text.accept(Component.translatable("item.beatjapgun.wrench.faces").withStyle(ChatFormatting.GRAY));
        text.accept(Component.translatable("item.beatjapgun.wrench.tooltip").withStyle(ChatFormatting.GRAY));
    }

    @Override public int getUseDuration(ItemStack stack, LivingEntity user) { return 40; }

    @Override public InteractionResult onItemUseFirst(ItemStack stack, UseOnContext context) {
        var player = context.getPlayer();
        if (player == null || player.isUsingItem()) return InteractionResult.PASS;
        var level = context.getLevel();
        var pos = context.getClickedPos();
        var target = level.getBlockEntity(pos);
        if (!(target instanceof PoweredMachineBlockEntity || target instanceof SteelFurnaceBlockEntity)) return InteractionResult.PASS;
        if (!target.getBlockState().getValue(PoweredMachineBlock.DAMAGED)) {
            if (!(target instanceof MachineIO machine)) return InteractionResult.PASS;
            if (!level.mayInteract(player, pos)) return InteractionResult.FAIL;
            if (!level.isClientSide()) {
                if (!machine.canOpen(player)) {
                    BaseContainerBlockEntity.sendChestLockedNotifications(Vec3.atCenterOf(pos), player,
                            target.getBlockState().getBlock().getName());
                    return InteractionResult.FAIL;
                }
                var side = context.getClickedFace();
                machine.itemFaces().cycle(side, context.isSecondaryUseActive());
                var mode = machine.itemFaces().mode(side);
                player.sendOverlayMessage(Component.translatable(mode.translationKey()).withColor(mode.color));
            }
            return InteractionResult.SUCCESS;
        }
        if (!player.mayBuild() || !level.mayInteract(player, pos)) return InteractionResult.FAIL;
        player.startUsingItem(context.getHand());
        if (!level.isClientSide() && player.isUsingItem()) repairs.put(player, target);
        return InteractionResult.CONSUME;
    }

    @Override public void onUseTick(Level level, LivingEntity user, ItemStack stack, int remaining) {
        if (level.isClientSide()) return;
        var target = repairs.get(user);
        if (target == null || target.isRemoved() || target.getLevel() != level
                || !target.getBlockState().getValue(PoweredMachineBlock.DAMAGED)
                || !lookingAt((Player) user, target)) user.stopUsingItem();
    }

    private static boolean lookingAt(Player player, BlockEntity target) {
        var hit = player.pick(player.blockInteractionRange(), 1, false);
        return hit.getType() == HitResult.Type.BLOCK && ((BlockHitResult) hit).getBlockPos().equals(target.getBlockPos());
    }

    @Override public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity user) {
        if (level instanceof ServerLevel server && user instanceof Player player) {
            var target = repairs.remove(player);
            if (target != null && player.mayBuild() && server.mayInteract(player, target.getBlockPos())
                    && PoweredMachineBlock.setDamaged(server, target.getBlockPos(), false)) {
                server.playSound(null, target.getBlockPos(), SoundEvents.IRON_GOLEM_REPAIR, SoundSource.BLOCKS, 1, 1);
            }
        }
        return stack;
    }

    @Override public void onStopUsing(ItemStack stack, LivingEntity user, int remaining) {
        if (!user.level().isClientSide()) repairs.remove(user);
    }
}
