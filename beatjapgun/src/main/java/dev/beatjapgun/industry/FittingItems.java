package dev.beatjapgun.industry;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.WorkshopModule;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomModelData;
import net.neoforged.neoforge.event.ModifyDefaultComponentsEvent;

public final class FittingItems {
    private static final CustomModelData FACTORY_MODEL =
            new CustomModelData(List.of(), List.of(), List.of(MaterialTier.FACTORY.getSerializedName()), List.of());

    private FittingItems() {}

    public static void setDefaults(ModifyDefaultComponentsEvent event) {
        for (var part : WorkshopModule.values())
            event.modify(Armory.module(part), (components, context, item) -> components.set(DataComponents.CUSTOM_MODEL_DATA, FACTORY_MODEL));
        for (String part : List.of("bayonet", "bipod", "sling"))
            event.modify(BuiltInRegistries.ITEM.getValue(Armory.id(part)),
                    (components, context, item) -> components.set(DataComponents.CUSTOM_MODEL_DATA, FACTORY_MODEL));
    }

    public static void setTier(ItemStack stack, MaterialTier tier) {
        if (tier == MaterialTier.FACTORY) stack.remove(Armory.MATERIAL_TIER.get());
        else stack.set(Armory.MATERIAL_TIER.get(), tier);
        var model = stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA, CustomModelData.EMPTY);
        String name = tier.getSerializedName();
        if (!model.strings().isEmpty() && model.strings().getFirst().equals(name)) return;
        var strings = new ArrayList<>(model.strings());
        if (strings.isEmpty()) strings.add(name);
        else strings.set(0, name);
        stack.set(DataComponents.CUSTOM_MODEL_DATA,
                new CustomModelData(model.floats(), model.flags(), List.copyOf(strings), model.colors()));
    }
}
