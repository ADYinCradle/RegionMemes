package dev.beatjapgun.armory;

import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class RedesignItems {
    public static DeferredItem<Item> COMPRESSED_ENCHANTED_GOLD;

    private RedesignItems() {}

    public static void register(DeferredRegister.Items items, IEventBus bus) {
        COMPRESSED_ENCHANTED_GOLD = items.registerSimpleItem("compressed_enchanted_gold",
                p -> p.component(DataComponents.ENCHANTMENT_GLINT_OVERRIDE, true));
        var ingredients = List.of(
                COMPRESSED_ENCHANTED_GOLD,
                items.registerSimpleItem("copper_wire_coil"),
                items.registerSimpleItem("electric_motor"),
                items.registerSimpleItem("rubber"),
                items.registerSimpleItem("diesel_bucket", p -> p.stacksTo(1)),
                items.registerSimpleItem("armor_steel_sheet"),
                items.registerSimpleItem("engine"),
                items.registerSimpleItem("track_link"),
                items.registerSimpleItem("tire"));
        var plates = List.of(
                items.registerSimpleItem("iron_plate_insert"),
                items.registerSimpleItem("iron_plate_insert_broken"),
                items.registerSimpleItem("carburized_steel_plate"),
                items.registerSimpleItem("carburized_steel_plate_broken"),
                items.registerSimpleItem("diamond_laminate_plate"),
                items.registerSimpleItem("diamond_laminate_plate_broken"),
                items.registerSimpleItem("netherite_lined_plate"),
                items.registerSimpleItem("netherite_lined_plate_broken"));
        var wrench = items.registerSimpleItem("wrench", p -> p.stacksTo(1));
        bus.addListener((BuildCreativeModeTabContentsEvent event) -> {
            if (event.getTabKey().equals(CreativeModeTabs.INGREDIENTS)) ingredients.forEach(event::accept);
            else if (event.getTabKey().equals(CreativeModeTabs.COMBAT)) plates.forEach(event::accept);
            else if (event.getTabKey().equals(CreativeModeTabs.TOOLS_AND_UTILITIES)) event.accept(wrench);
        });
    }
}
