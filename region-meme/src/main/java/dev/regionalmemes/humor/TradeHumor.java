package dev.regionalmemes.humor;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Prediction;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.animal.golem.IronGolem;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignText;
import net.minecraft.world.level.block.entity.SignTextSlot;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

final class TradeHumor {
    private static final String SWAP = "regional_memes:scam_replacement_day";
    private static final String MEDICINE = "regional_memes:putian_medicine";
    private static final String SHRIMP_SIGN = "regional_memes:shrimp_sign";
    private static final Map<ServerLevel, Map<UUID, Dispute>> DISPUTES = new WeakHashMap<>();

    private record Dispute(UUID villager, long until, UUID golem, BlockPos golemStart, long leaveAt) {}

    static void register() {
        Meme.registerSpecial(Humor.id("schedule_scam_replacement"), TradeHumor::scheduleSwap);
        Meme.registerConfigured(Humor.id("fisherman_sign"), json -> {
            String line = json.string("line");
            return context -> fishermanSign(context, line);
        });
        Meme.registerConfigured(Humor.id("shrimp_bill"), json -> {
            int shrimp = json.integer("shrimp", 38, 1, 64);
            int price = json.integer("per_shrimp", 38, 1, 64);
            return context -> shrimpBill(context, shrimp, price);
        });
        Meme.registerSpecial(Humor.id("putian_exam"), TradeHumor::examine);
        RustFactory.register();
        FujianTravel.register();
        NeoForge.EVENT_BUS.addListener(TradeHumor::askGolem);
        NeoForge.EVENT_BUS.addListener(TradeHumor::drinkMedicine);
    }

    private static void scheduleSwap(Meme.Context context) {
        var data = context.speaker().getPersistentData();
        if (!data.contains(SWAP)) data.putLong(SWAP, MemeEvents.day(context.level()) + 1);
    }

    static boolean pendingSwap(Villager villager) { return villager.getPersistentData().contains(SWAP); }

    static void finishVillager(ServerLevel level, Villager villager) {
        RustFactory.finishDirector(level, villager);
        if (!villager.isAlive() || !pendingSwap(villager) || !Humor.enabled(Humor.id("r01"))
                || MemeEvents.day(level) < villager.getPersistentData().getLongOr(SWAP, Long.MAX_VALUE)) return;
        if (villager.isVehicle() || villager.isPassenger() || villager.isLeashed()) return;
        if (villager.getTradingPlayer() instanceof ServerPlayer player) player.closeContainer();
        if (villager.isSleeping()) villager.stopSleeping();
        var replacement = restore(level, save(level, villager));
        if (replacement == null) return;
        replacement.setUUID(UUID.randomUUID());
        replacement.getPersistentData().remove(SWAP);
        var data = replacement.getVillagerData();
        var types = level.registryAccess().lookupOrThrow(Registries.VILLAGER_TYPE).listElements()
                .filter(type -> !type.equals(data.type())).toList();
        if (!types.isEmpty()) replacement.setVillagerData(data.withType(types.get(level.getRandom().nextInt(types.size()))));
        var work = jobSite(level, villager);
        if (work != null && !Decoration.loaded(level, work)) return;
        if (work != null) {
            var feet = standingSpot(level, work, 2);
            if (feet != null) replacement.snapTo(feet, villager.getYRot(), villager.getXRot());
        }
        // The replacement inherits the original Brain and its claimed POIs.
        if (level.addFreshEntity(replacement)) villager.discard();
    }

    static BlockPos jobSite(ServerLevel level, Villager villager) {
        return villager.getBrain().getMemory(MemoryModuleType.JOB_SITE)
                .filter(site -> site.dimension().equals(level.dimension())).map(site -> site.pos()).orElse(null);
    }

    static CompoundTag save(ServerLevel level, Villager villager) {
        var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
        villager.saveWithoutId(output);
        return output.buildResult();
    }

    static Villager restore(ServerLevel level, CompoundTag saved) {
        var villager = EntityTypes.VILLAGER.create(level, EntitySpawnReason.COMMAND);
        if (villager != null) villager.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
        return villager;
    }

    static void releasePois(Villager villager) {
        for (var memory : List.of(MemoryModuleType.HOME, MemoryModuleType.JOB_SITE,
                MemoryModuleType.POTENTIAL_JOB_SITE, MemoryModuleType.MEETING_POINT)) {
            villager.releasePoi(memory);
            villager.getBrain().eraseMemory(memory);
        }
    }

    static boolean standing(ServerLevel level, BlockPos feet) {
        return Decoration.loaded(level, feet.below()) && Decoration.loaded(level, feet.above())
                && level.isEmptyBlock(feet) && level.isEmptyBlock(feet.above())
                && level.getBlockState(feet.below()).isFaceSturdy(level, feet.below(), Direction.UP);
    }

    static BlockPos standingSpot(ServerLevel level, BlockPos center, int radius) {
        for (var pos : BlockPos.withinBoxByManhattanDistance(center, radius, 2, radius)) {
            if (standing(level, pos)) return pos.immutable();
        }
        return null;
    }

    static boolean placeSign(ServerLevel level, BlockPos pos, String key) {
        return standing(level, pos) && level.setBlock(pos, Blocks.OAK_SIGN.defaultBlockState(), Block.UPDATE_ALL)
                && writeSign(level, pos, key);
    }

    static boolean writeSign(ServerLevel level, BlockPos pos, String key) {
        if (!Decoration.loaded(level, pos) || !(level.getBlockEntity(pos) instanceof SignBlockEntity sign)) return false;
        BlockState block = sign.getBlockState();
        List<Component> lines = List.of(Component.translatable(key), Component.empty(), Component.empty(), Component.empty());
        var text = new SignText(lines, lines, DyeColor.BLACK, false);
        sign.setText(text, SignTextSlot.FRONT);
        sign.setText(text, SignTextSlot.BACK);
        sign.setWaxed(true);
        level.sendBlockUpdated(pos, block, block, Block.UPDATE_CLIENTS);
        return true;
    }

    private static void fishermanSign(Meme.Context context, String line) {
        var villager = context.speaker();
        if (villager == null || villager.isBaby() || villager.getPersistentData().contains(SHRIMP_SIGN)) return;
        var work = jobSite(context.level(), villager);
        var center = work == null ? villager.blockPosition() : work;
        if (work != null && !Decoration.loaded(context.level(), work)) return;
        for (var pos : BlockPos.withinBoxByManhattanDistance(center, 3, 1, 3)) {
            if (pos.distSqr(center) < 2 || !context.village().contains(pos, 0)
                    || !placeSign(context.level(), pos, line)) continue;
            villager.getPersistentData().putLong(SHRIMP_SIGN, pos.asLong());
            return;
        }
    }

    private static void shrimpBill(Meme.Context context, int shrimp, int price) {
        var player = context.player();
        var villager = context.speaker();
        if (player == null || villager == null) return;
        int remaining = shrimp * price - context.offer().getCostA().getCount();
        // The trade slot can hold emeralds put there by the offer autofill.
        if (player.containerMenu instanceof MerchantMenu menu) {
            for (int i = 0; i < 2; i++) remaining -= take(menu.getSlot(i).getItem(), remaining, true);
        }
        var inventory = player.getInventory();
        for (int i = 0; i < Inventory.INVENTORY_SIZE && remaining > 0; i++) {
            if (i != inventory.getSelectedSlot()) remaining -= take(inventory.getItem(i), remaining, true);
        }
        int items = remaining / price;
        for (int i = Inventory.INVENTORY_SIZE - 1; i >= 0 && items > 0; i--) {
            var stack = inventory.getItem(i);
            if (i != inventory.getSelectedSlot() && !stack.is(HumorItems.SHRIMP_PLATTER.get())) {
                items -= take(stack, items, false);
            }
        }
        inventory.setChanged();
        var level = context.level();
        var cases = DISPUTES.computeIfAbsent(level, ignored -> new HashMap<>());
        if (!cases.containsKey(player.getUUID()) || cases.get(player.getUUID()).golem == null) {
            cases.put(player.getUUID(), new Dispute(villager.getUUID(), level.getGameTime() + 2400, null, null, 0));
        }
    }

    private static int take(ItemStack stack, int count, boolean emerald) {
        if (count <= 0 || stack.isEmpty() || stack.is(Items.EMERALD) != emerald) return 0;
        int taken = Math.min(count, stack.getCount());
        stack.shrink(taken);
        return taken;
    }

    private static void askGolem(PlayerInteractEvent.EntityInteract event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || !(event.getTarget() instanceof IronGolem golem)
                || event.getHand() != InteractionHand.MAIN_HAND || !(golem.level() instanceof ServerLevel level)
                || golem.getTarget() != null || !Humor.enabled(Humor.id("r10"))) return;
        var cases = DISPUTES.get(level);
        if (cases == null) return;
        var dispute = cases.get(player.getUUID());
        if (dispute == null || dispute.golem != null || dispute.until <= level.getGameTime()
                || cases.values().stream().anyMatch(other -> golem.getUUID().equals(other.golem))
                || !(level.getEntity(dispute.villager) instanceof Villager villager)
                || golem.distanceToSqr(villager) > 32 * 32) return;
        if (golem.distanceToSqr(villager) > 9) {
            var path = golem.getNavigation().createPath(villager, 2);
            if (path == null || !path.canReach() || !golem.getNavigation().moveTo(path, .9)) return;
        }
        cases.put(player.getUUID(), new Dispute(dispute.villager, dispute.until, golem.getUUID(), golem.blockPosition(), 0));
        event.setCancellationResult(InteractionResult.SUCCESS_SERVER);
        event.setCanceled(true);
    }

    static void tick(ServerLevel level) {
        long now = level.getGameTime();
        if (now % 20 != 0) return;
        var cases = DISPUTES.get(level);
        if (cases == null) return;
        for (var it = cases.entrySet().iterator(); it.hasNext();) {
            var entry = it.next();
            var dispute = entry.getValue();
            if (dispute.until <= now || !Humor.enabled(Humor.id("r10"))) {
                it.remove();
                continue;
            }
            if (dispute.golem == null) continue;
            if (!(level.getEntity(dispute.golem) instanceof IronGolem golem) || golem.getTarget() != null
                    || !(level.getEntity(dispute.villager) instanceof Villager villager)) {
                it.remove();
                continue;
            }
            if (dispute.leaveAt > 0) {
                if (now >= dispute.leaveAt) {
                    golem.getNavigation().moveTo(dispute.golemStart.getX() + .5, dispute.golemStart.getY(),
                            dispute.golemStart.getZ() + .5, .8);
                    it.remove();
                } else golem.getNavigation().stop();
            } else if (golem.distanceToSqr(villager) <= 9) {
                golem.getNavigation().stop();
                var message = Component.translatable("meme.regional_memes.chat", golem.getDisplayName(),
                        Component.translatable("meme.regional_memes.r10.golem"));
                for (var player : level.players()) if (player.distanceToSqr(golem) <= 32 * 32) player.sendSystemMessage(message);
                entry.setValue(new Dispute(dispute.villager, dispute.until, dispute.golem, dispute.golemStart, now + 80));
            } else if (golem.getNavigation().isDone()) golem.getNavigation().moveTo(villager, .9);
        }
    }

    private static void examine(Meme.Context context) {
        var player = context.player();
        if (player == null) return;
        var inventory = player.getInventory();
        int emeralds = 0;
        for (int i = 0; i < Inventory.INVENTORY_SIZE; i++) {
            var stack = inventory.getItem(i);
            if (stack.is(Items.EMERALD)) emeralds += stack.getCount();
        }
        int due = emeralds / 2;
        for (int i = 0; i < Inventory.INVENTORY_SIZE && due > 0; i++) due -= take(inventory.getItem(i), due, true);
        inventory.setChanged();
        var medicine = new ItemStack(Items.POTION);
        medicine.set(DataComponents.POTION_CONTENTS, new PotionContents(Potions.WATER));
        medicine.set(DataComponents.CUSTOM_NAME, Component.translatable("meme.regional_memes.r16.drug"));
        medicine.set(DataComponents.LORE, new ItemLore(List.of(Component.translatable("meme.regional_memes.r16.drug_lore"))));
        CustomData.update(DataComponents.CUSTOM_DATA, medicine, tag -> tag.putBoolean(MEDICINE, true));
        inventory.placeItemBackInInventory(medicine, Prediction.SERVER_ONLY);
    }

    private static void drinkMedicine(LivingEntityUseItemEvent.Finish event) {
        var item = event.getItem();
        if (event.getEntity().level() instanceof ServerLevel && item.is(Items.POTION)
                && item.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag().getBooleanOr(MEDICINE, false)) {
            event.getEntity().heal(1);
        }
    }

    private TradeHumor() {}
}
