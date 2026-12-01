package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.HumorTrades;
import dev.regionalmemes.humor.MemeEvents;
import dev.regionalmemes.humor.NanningProject;
import dev.regionalmemes.humor.TianjinIncident;
import java.util.List;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.MerchantOffers;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.gen.Invoker;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Villager.class)
abstract class VillagerTradeMixin implements HumorTrades.Access {
    @Unique private HumorTrades.Policy regionalMemes$opening;
    @Unique private HumorTrades.Policy regionalMemes$resuming;

    @Invoker("startTrading")
    abstract void regionalMemes$startTrading(Player player);

    @Override
    public void regionalMemes$resume(ServerPlayer player, HumorTrades.Policy policy) {
        regionalMemes$resuming = policy;
        try {
            regionalMemes$startTrading(player);
        } finally {
            regionalMemes$resuming = null;
        }
    }

    @Inject(method = "mobInteract", at = @At("HEAD"), cancellable = true)
    private void regionalMemes$interact(Player player, InteractionHand hand, CallbackInfoReturnable<InteractionResult> result) {
        var villager = (Villager) (Object) this;
        if (hand != InteractionHand.MAIN_HAND || !(player instanceof ServerPlayer server) || server.isSpectator()
                || !villager.isAlive() || villager.isSleeping() || player.getItemInHand(hand).is(Items.VILLAGER_SPAWN_EGG)) return;
        if (HumorTrades.onInteract(server, villager)) {
            result.setReturnValue(InteractionResult.SUCCESS_SERVER);
        } else if (!villager.isBaby() && !villager.isTrading() && villager.getOffers().isEmpty()
                && HumorTrades.hasAddedTrades(server, villager)) {
            server.awardStat(net.minecraft.stats.Stats.TALKED_TO_VILLAGER);
            regionalMemes$startTrading(server);
            result.setReturnValue(InteractionResult.SUCCESS_SERVER);
        }
    }

    @Inject(method = "startTrading", at = @At("HEAD"), cancellable = true)
    private void regionalMemes$checkTrade(Player player, CallbackInfo info) {
        if (!(player instanceof ServerPlayer server)) return;
        regionalMemes$opening = regionalMemes$resuming != null ? regionalMemes$resuming
                : HumorTrades.beforeOpen(server, (Villager) (Object) this);
        if (regionalMemes$opening == null) info.cancel();
    }

    @Inject(method = "customServerAiStep", at = @At("HEAD"), cancellable = true)
    private void regionalMemes$behavior(ServerLevel level, CallbackInfo info) {
        var villager = (Villager) (Object) this;
        if ((level.getGameTime() + villager.getId()) % 20 == 0) {
            for (var memory : List.of(MemoryModuleType.POTENTIAL_JOB_SITE, MemoryModuleType.JOB_SITE)) {
                var site = villager.getBrain().getMemory(memory).orElse(null);
                if (site != null && site.dimension().equals(level.dimension())
                        && !MemeEvents.allowsJobSite(level, villager, site.pos())) {
                    villager.releasePoi(memory);
                    villager.getBrain().eraseMemory(memory);
                    villager.getBrain().eraseMemory(MemoryModuleType.WALK_TARGET);
                    villager.getNavigation().stop();
                }
            }
        }
        if (TianjinIncident.controlsAi(villager, level) || NanningProject.controlsAi(villager, level)
                || MemeEvents.fighting(villager, level)) info.cancel();
    }

    @Redirect(method = "startTrading", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/npc/villager/Villager;openTradingScreen(Lnet/minecraft/world/entity/player/Player;Lnet/minecraft/network/chat/Component;I)V"))
    private void regionalMemes$menu(Villager villager, Player player, Component title, int level) {
        var policy = regionalMemes$opening;
        regionalMemes$opening = null;
        if (policy == null) villager.openTradingScreen(player, title, level);
        else HumorTrades.open(villager, player, title, level, policy);
    }

    @Redirect(method = "updateSpecialPrices", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/player/Player;sendMerchantOffers(ILnet/minecraft/world/item/trading/MerchantOffers;IIZZ)V"))
    private void regionalMemes$refresh(Player player, int menu, MerchantOffers offers, int level, int xp,
            boolean progress, boolean restocks) {
        HumorTrades.refresh((Villager) (Object) this, player, menu, offers, level, xp, progress, restocks);
    }

    @Inject(method = {"canRestock", "shouldRestock"}, at = @At("HEAD"), cancellable = true)
    private void regionalMemes$canRestock(CallbackInfoReturnable<Boolean> result) {
        if (!HumorTrades.rests((Villager) (Object) this)) result.setReturnValue(false);
    }

    @Inject(method = {"restock", "catchUpDemand"}, at = @At("HEAD"), cancellable = true)
    private void regionalMemes$restock(CallbackInfo info) {
        if (!HumorTrades.rests((Villager) (Object) this)) info.cancel();
    }
}
