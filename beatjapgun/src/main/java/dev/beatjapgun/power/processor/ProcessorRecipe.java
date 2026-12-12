package dev.beatjapgun.power.processor;

import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.processor.ProcessorBlockEntity.Need;
import java.util.Arrays;
import java.util.List;
import java.util.function.Predicate;
import java.util.function.Supplier;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.ItemTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.common.Tags;
import org.jspecify.annotations.Nullable;

record ProcessorRecipe(String id, Supplier<ItemStack> result, Material... materials) {
    private static final TagKey<Item> ZINC = tag("ingots/zinc"), RUBBER = tag("rubbers");
    private static final Item RUBBER_ITEM = item("rubber");
    private static final Material WATER_BUCKET = need(Items.WATER_BUCKET, 1);
    static final Item DIESEL = item("diesel_bucket");

    static final List<ProcessorRecipe> SMELTING = List.of(
            new ProcessorRecipe("steel", () -> Armory.STEEL_INGOT.toStack(2),
                    need(Tags.Items.INGOTS_IRON, 1), need(ItemTags.COALS, 1)),
            new ProcessorRecipe("brass", () -> Armory.BRASS_INGOT.toStack(2),
                    need(Tags.Items.INGOTS_COPPER, 1), need(ZINC, 1)),
            new ProcessorRecipe("slime_rubber", () -> new ItemStack(RUBBER_ITEM, 2),
                    need(Tags.Items.SLIME_BALLS, 2), need(ItemTags.COALS, 1)),
            new ProcessorRecipe("kelp_rubber", () -> new ItemStack(RUBBER_ITEM, 2),
                    need(Items.DRIED_KELP, 4), need(ItemTags.COALS, 1)));

    static final List<ProcessorRecipe> PLATES = List.of(
            plate(PlateTier.IRON, steel(2), need(Tags.Items.LEATHERS, 1)),
            plate(PlateTier.STEEL, steel(2), need(ItemTags.COALS, 2), need(Tags.Items.LEATHERS, 1)),
            plate(PlateTier.DIAMOND, need(PlateTier.STEEL.plate(), 1), need(PlateTier.DIAMOND.material, 1)),
            plate(PlateTier.NETHERITE, need(PlateTier.DIAMOND.plate(), 1), need(PlateTier.NETHERITE.material, 1)),
            recycle(PlateTier.IRON, 4), recycle(PlateTier.STEEL, 2),
            recycle(PlateTier.DIAMOND, 1), recycle(PlateTier.NETHERITE, 1));

    static final List<ProcessorRecipe> PARTS = List.of(
            part("engine", steel(6), need(Tags.Items.INGOTS_COPPER, 2), need(Tags.Items.DUSTS_REDSTONE, 1)),
            // Prefer a track link when both rubber recipes fit.
            part("track_link", steel(4), need(RUBBER, 2)),
            part("tire", steel(1), need(RUBBER, 2)),
            part("armor_steel_sheet", steel(4)));

    static final List<ProcessorRecipe> OILS = List.of(
            oil("wheat", need(Items.WHEAT_SEEDS, 16)), oil("beetroot", need(Items.BEETROOT, 8)),
            oil("kelp", need(Items.DRIED_KELP, 8)), oil("coal", need(ItemTags.COALS, 6)));

    private record Material(Predicate<ItemStack> accepts, int count) {
        boolean reserve(ProcessorBlockEntity machine, int[] costs, int first, int end, @Nullable List<Need> missing) {
            int left = count;
            for (int slot = first; slot < end && left > 0; slot++) {
                var stack = machine.getItem(slot);
                if (!accepts.test(stack)) continue;
                int used = Math.min(left, stack.getCount() - costs[slot]);
                costs[slot] += used;
                left -= used;
            }
            if (left == 0) return true;
            if (missing == null) return false;
            missing.add(new Need(first, end, left, accepts));
            return true;
        }
    }

    private static TagKey<Item> tag(String name) {
        return TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", name));
    }

    private static Item item(String id) {
        return BuiltInRegistries.ITEM.getValueOrThrow(ResourceKey.create(Registries.ITEM, Armory.id(id)));
    }

    private static Material need(Item item, int count) { return new Material(stack -> stack.is(item), count); }
    private static Material need(TagKey<Item> tag, int count) { return new Material(stack -> stack.is(tag), count); }
    private static Material steel(int count) { return need(Armory.STEEL_INGOTS, count); }

    private static ProcessorRecipe plate(PlateTier tier, Material... materials) {
        return new ProcessorRecipe(tier.id, () -> new ItemStack(tier.plate()), materials);
    }

    private static ProcessorRecipe recycle(PlateTier tier, int originalCost) {
        int plates = originalCost == 1 ? 2 : 1;
        return new ProcessorRecipe("recycle_" + tier.id, () -> {
            var material = BuiltInRegistries.ITEM.getTagOrEmpty(tier.material).iterator();
            return material.hasNext() ? new ItemStack(material.next(), originalCost * plates / 2) : ItemStack.EMPTY;
        }, need(tier.broken(), plates));
    }

    private static ProcessorRecipe part(String id, Material... materials) {
        var part = item(id);
        return new ProcessorRecipe(id, () -> new ItemStack(part), materials);
    }

    private static ProcessorRecipe oil(String id, Material feed) {
        return new ProcessorRecipe(id, () -> new ItemStack(DIESEL), feed);
    }

    boolean accepts(ItemStack stack) {
        for (var material : materials) if (material.accepts.test(stack)) return true;
        return false;
    }

    // Reserve counts across unordered stacks. Nothing leaves the slots until the last tick.
    boolean plan(ProcessorBlockEntity machine, int[] costs, @Nullable List<Need> missing) {
        Arrays.fill(costs, 0);
        boolean refinery = machine.kind == ProcessorKind.OIL_REFINERY;
        int slots = refinery ? ProcessorKind.WATER : costs.length;
        for (var material : materials) {
            if (!material.reserve(machine, costs, 0, slots, missing)) return false;
        }
        if (refinery) return WATER_BUCKET.reserve(machine, costs, ProcessorKind.WATER, costs.length, missing);
        // An incomplete recipe with extra ingredients must not fall back to a cheaper one.
        for (int slot = 0; slot < slots; slot++) {
            var stack = machine.getItem(slot);
            if (costs[slot] == 0 && !stack.isEmpty() && !accepts(stack)) return false;
        }
        return true;
    }
}
