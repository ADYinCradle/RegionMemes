package dev.beatjapgun.armory;

import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import java.util.List;
import java.util.function.Predicate;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.common.Tags;

public record WorkshopEmplacement(Item result, List<Material> materials) {
    public record Material(String label, int count, Predicate<ItemStack> accepts) {}

    public static final List<WorkshopEmplacement> RECIPES = List.of(
            recipe(Kind.MAXIM_TYPE24, barrels(2), steel(10), redstone(4)),
            recipe(Kind.MORTAR_82, barrels(4), steel(12), redstone(6)),
            recipe(Kind.BARREL_PROJECTOR, new Material("kit_iron", 8, s -> s.is(Tags.Items.INGOTS_IRON)), redstone(4)));

    private static WorkshopEmplacement recipe(Kind kind, Material... materials) {
        var item = BuiltInRegistries.ITEM.getValueOrThrow(ResourceKey.create(Registries.ITEM, Armory.id(kind.id())));
        return new WorkshopEmplacement(item, List.of(materials));
    }

    private static Material barrels(int count) {
        return new Material("parts_barrel", count, s -> s.is(Armory.GUN_BARREL.get()));
    }

    private static Material steel(int count) {
        return new Material("kit_steel", count, s -> s.is(Armory.STEEL_INGOTS));
    }

    private static Material redstone(int count) {
        return new Material("kit_redstone", count, s -> s.is(Tags.Items.DUSTS_REDSTONE));
    }
}
