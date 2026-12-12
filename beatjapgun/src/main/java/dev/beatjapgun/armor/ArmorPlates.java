package dev.beatjapgun.armor;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.GunTierConfig;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.TagKey;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.util.Prediction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.inventory.AnvilMenu;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.AnvilUpdateEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ArmorPlates {
    private static final TagKey<Item> CHESTPLATES = TagKey.create(Registries.ITEM, Armory.id("plate_chestplates"));
    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, BeatjapGun.MOD_ID);
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<List<Plate>>> PLATES =
            COMPONENTS.registerComponentType("armor_plates", b -> b.persistent(Plate.CODEC.listOf(0, 3)));
    private static final DeferredHolder<DataComponentType<?>, DataComponentType<Float>> REMAINING =
            COMPONENTS.registerComponentType("plate_remaining", b -> b.persistent(ExtraCodecs.POSITIVE_FLOAT));

    public record Plate(PlateTier tier, float remaining) {
        private static final Codec<Plate> CODEC = RecordCodecBuilder.create(i -> i.group(
                PlateTier.CODEC.fieldOf("tier").forGetter(Plate::tier),
                ExtraCodecs.POSITIVE_FLOAT.fieldOf("remaining").forGetter(Plate::remaining)
        ).apply(i, Plate::new));

        ItemStack asItem() {
            var stack = new ItemStack(tier.plate());
            if (remaining < GunTierConfig.capacity(tier)) stack.set(REMAINING.get(), remaining);
            return stack;
        }
    }

    private ArmorPlates() {}

    public static void register(IEventBus bus) {
        COMPONENTS.register(bus);
        NeoForge.EVENT_BUS.addListener(ArmorPlates::anvil);
        NeoForge.EVENT_BUS.addListener(ArmorPlates::remove);
        NeoForge.EVENT_BUS.addListener(ArmorPlates::tooltip);
        if (ModList.get().isLoaded("beatjap")) SoldierPlates.register();
    }

    public static int slots(ItemStack chest) {
        if (!chest.is(CHESTPLATES)) return 0;
        if (chest.is(Items.NETHERITE_CHESTPLATE)) return 3;
        return chest.is(Items.IRON_CHESTPLATE) || chest.is(Items.DIAMOND_CHESTPLATE) ? 2 : 1;
    }

    // Bottom to top. Only the last entry sets the share for the whole hit.
    public static List<Plate> of(ItemStack chest) { return chest.getOrDefault(PLATES.get(), List.of()); }

    static void set(ItemStack chest, List<Plate> plates) {
        if (plates.isEmpty()) chest.remove(PLATES.get());
        else chest.set(PLATES.get(), List.copyOf(plates));
    }

    static boolean hasRoom(ItemStack chest) { return of(chest).size() < slots(chest); }

    static void install(ItemStack chest, PlateTier tier, ItemStack stack) {
        var plates = new ArrayList<>(of(chest));
        float capacity = GunTierConfig.capacity(tier);
        plates.add(new Plate(tier, Math.min(capacity, stack.getOrDefault(REMAINING.get(), capacity))));
        set(chest, plates);
    }

    private static void remove(PlayerInteractEvent.RightClickItem event) {
        var player = event.getEntity();
        if (event.getHand() != InteractionHand.MAIN_HAND || !player.isShiftKeyDown() || !player.getOffhandItem().isEmpty()) return;
        var chest = event.getItemStack();
        var plates = of(chest);
        if (plates.isEmpty() || !chest.is(CHESTPLATES)) return;
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);
        if (!player.level().isClientSide()) {
            set(chest, plates.subList(0, plates.size() - 1));
            player.getInventory().placeItemBackInInventory(plates.getLast().asItem(), Prediction.SERVER_ONLY);
            equipSound(player);
        }
    }

    static void equipSound(LivingEntity user) {
        user.level().playSound(null, user.blockPosition(), SoundEvents.ARMOR_EQUIP_IRON.value(), user.getSoundSource(), .8F, 1F);
    }

    private static void anvil(AnvilUpdateEvent event) {
        var left = event.getLeft();
        var right = event.getRight();
        if (left.getCount() != 1 || right.isEmpty()) return;
        if (right.getItem() instanceof PlateItem plate && hasRoom(left)) {
            install(left, plate.tier, right);
            freeResult(event, left);
            return;
        }
        for (var tier : PlateTier.values()) {
            if (left.is(tier.broken()) && right.is(tier.material)) {
                freeResult(event, new ItemStack(tier.plate()));
                return;
            }
        }
    }

    private static void freeResult(AnvilUpdateEvent event, ItemStack output) {
        event.setOutput(output);
        event.setMaterialCost(1);
        event.setXpCost(0);
    }

    public static boolean isPlateResult(AnvilMenu menu) {
        var result = menu.getSlot(AnvilMenu.RESULT_SLOT).getItem();
        if (result.getItem() instanceof PlateItem plate)
            return menu.getSlot(AnvilMenu.INPUT_SLOT).getItem().is(plate.tier.broken());
        return result.has(PLATES.get()) && menu.getSlot(AnvilMenu.ADDITIONAL_SLOT).getItem().getItem() instanceof PlateItem;
    }

    private static void tooltip(ItemTooltipEvent event) {
        var stack = event.getItemStack();
        int slots = slots(stack);
        if (slots > 0) event.getToolTip().add(Component.translatable("armory.beatjapgun.plates", of(stack).size(), slots)
                .withStyle(ChatFormatting.GRAY));
    }
}
