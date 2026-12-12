package dev.beatjapgun.checks;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.HistoricGun;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.capture.DamagedBlank;
import dev.beatjapgun.industry.GunTierUpgradeRecipe;
import dev.beatjapgun.industry.LatheRecipe;
import dev.beatjapgun.industry.SteelSmeltingRecipe;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.MapItem;
import net.minecraft.world.item.component.WrittenBookContent;
import net.minecraft.world.item.crafting.*;
import net.minecraft.world.item.crafting.display.ShapedCraftingRecipeDisplay;
import net.minecraft.world.item.crafting.display.ShapelessCraftingRecipeDisplay;
import net.minecraft.world.item.crafting.display.SlotDisplayContext;
import net.minecraft.world.level.block.entity.BannerPatternLayers;
import net.minecraft.world.level.block.entity.BannerPatterns;

final class CraftingRecipeChecks {
    static void captureOnly(GameTestHelper test) {
        var level = test.getLevel();
        var context = SlotDisplayContext.fromLevel(level);
        var captured = new ArrayList<ItemStack>();
        for (var body : WeaponBody.values()) {
            if (!body.faction.equals("japan")) continue;
            test.assertTrue(Armory.blank(body) == null, "No body blank for " + body);
            captured.add(new ItemStack(Armory.gun(body)));
            var blank = new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id(body.id() + "_damaged_blank")));
            test.assertTrue(blank.getItem() instanceof DamagedBlank && blank.getMaxStackSize() == 1 && Armory.bodyOf(blank) == null,
                    "Unstackable captured blank outside the workshop for " + body);
            captured.add(blank);
        }

        for (var holder : level.recipeAccess().getRecipes()) {
            var id = holder.id().identifier();
            switch (holder.value()) {
                case LatheRecipe lathe -> assertNoCapture(test, id, lathe.result().create());
                case SteelSmeltingRecipe steel -> assertNoCapture(test, id, steel.result().create());
                case GunTierUpgradeRecipe upgrade -> upgrade.baseIngredient().items().forEach(base -> {
                    var input = new ItemStack(base.value());
                    var result = upgrade.assemble(new SmithingRecipeInput(ItemStack.EMPTY, input, ItemStack.EMPTY));
                    if (isCaptureOnly(result))
                        test.assertTrue(result.getItem() instanceof HistoricGun && result.is(input.getItem()),
                                "Smithing " + id + " must retain the original gun");
                });
                case CraftingRecipe crafting when crafting.display().isEmpty() -> {
                    if (crafting instanceof RepairItemRecipe) {
                        for (var stack : captured) {
                            var input = grid(List.of(stack, stack.copy()));
                            test.assertFalse(crafting.matches(input, level), id + " accepts two " + stack);
                            assertNoCapture(test, id, crafting.assemble(input));
                        }
                    }
                    for (var input : inputs(test, id, crafting)) assertNoCapture(test, id, crafting.assemble(input));
                }
                default -> holder.value().display().forEach(display -> display.result().resolveForStacks(context)
                        .forEach(result -> assertNoCapture(test, id, result)));
            }
        }
        test.succeed();
    }

    private static boolean isCaptureOnly(ItemStack stack) {
        return stack.getItem() instanceof DamagedBlank
                || stack.getItem() instanceof HistoricGun gun && gun.body.faction.equals("japan");
    }

    private static void assertNoCapture(GameTestHelper test, Identifier id, ItemStack result) {
        test.assertFalse(isCaptureOnly(result), "Recipe " + id + " produces a capture-only item " + result);
    }

    static void collisions(GameTestHelper test) {
        var level = test.getLevel();
        var crafting = new LinkedHashMap<Identifier, CraftingRecipe>();
        for (var holder : level.recipeAccess().getRecipes()) {
            if (holder.value() instanceof CraftingRecipe recipe && recipe.getType() == RecipeType.CRAFTING) {
                crafting.put(holder.id().identifier(), recipe);
            }
        }
        var modRecipes = crafting.entrySet().stream()
                .filter(entry -> entry.getKey().getNamespace().equals(BeatjapGun.MOD_ID)).toList();
        // Survival order: the fuel furnace supplies steel before the first powered machines.
        var industry = List.of("iron_plate_insert", "copper_wire_coil", "steel_furnace",
                "steam_generator", "power_cable", "arc_furnace", "electric_motor",
                "charcoal_gas_generator", "water_wheel_generator", "wind_turbine", "diesel_generator",
                "wire_post", "battery_box", "wrench", "plate_press", "vehicle_part_press", "oil_refinery",
                "machine_lathe", "ammo_press", "conveyor_belt", "belt_loader", "sorting_belt",
                "steel_rope", "ropeway_tower", "ropeway_station");
        var available = new HashSet<Identifier>();
        for (var name : industry) {
            var id = Armory.id(name);
            var recipe = crafting.get(id);
            test.assertTrue(recipe instanceof ShapedRecipe, "Missing shaped recipe " + id);
            for (var slot : ((ShapedRecipe) recipe).getIngredients()) {
                if (slot.isEmpty()) continue;
                test.assertTrue(slot.get().items().map(item -> BuiltInRegistries.ITEM.getKey(item.value()))
                                .anyMatch(key -> key.getNamespace().equals("minecraft") || available.contains(key)),
                        id + " requires an unavailable ingredient " + slot.get());
            }
            available.add(id);
            if (name.equals("steel_furnace")) available.add(Armory.id("steel_ingot"));
        }

        var pressOnly = List.of(PlateTier.STEEL.plate(), PlateTier.DIAMOND.plate(), PlateTier.NETHERITE.plate());
        for (var entry : modRecipes) {
            var id = entry.getKey();
            var recipe = entry.getValue();
            for (var input : inputs(test, id, recipe)) {
                var matches = crafting.entrySet().stream().filter(other -> other.getValue().matches(input, level))
                        .map(other -> other.getKey()).toList();
                test.assertTrue(matches.equals(List.of(id)), id + " input matches " + matches);
                var result = recipe.assemble(input);
                test.assertFalse(pressOnly.contains(result.getItem()), id + " crafts a press-only plate");
                if (industry.contains(id.getPath())) {
                    int count = switch (id.getPath()) {
                        case "wire_post", "belt_loader" -> 2;
                        case "steel_rope" -> 3;
                        case "power_cable" -> 8;
                        case "conveyor_belt" -> 16;
                        default -> 1;
                    };
                    test.assertTrue(result.getCount() == count && id.equals(BuiltInRegistries.ITEM.getKey(result.getItem())),
                            id + " must craft " + count + " matching items, got " + result);
                }
            }
        }

        var vanillaRecipes = crafting.entrySet().stream()
                .filter(entry -> entry.getKey().getNamespace().equals("minecraft")).toList();
        test.assertTrue(!vanillaRecipes.isEmpty(), "No vanilla crafting recipes loaded");
        for (var vanilla : vanillaRecipes) {
            for (var input : inputs(test, vanilla.getKey(), vanilla.getValue())) {
                var matches = modRecipes.stream().filter(entry -> entry.getValue().matches(input, level))
                        .map(entry -> entry.getKey()).toList();
                test.assertTrue(matches.isEmpty(), vanilla.getKey() + " input also matches " + matches);
            }
        }
        test.succeed();
    }

    private static List<CraftingInput> inputs(GameTestHelper test, Identifier id, CraftingRecipe recipe) {
        var level = test.getLevel();
        var context = SlotDisplayContext.fromLevel(level);
        var inputs = new ArrayList<CraftingInput>();
        for (var display : recipe.display()) {
            if (display instanceof ShapedCraftingRecipeDisplay shaped) {
                var slots = shaped.ingredients().stream().map(slot -> slot.resolveForFirstStack(context)).toList();
                var input = CraftingInput.of(shaped.width(), shaped.height(), slots);
                inputs.add(input);
                var mirrored = new ArrayList<>(slots);
                for (int row = 0; row < shaped.height(); row++) {
                    Collections.reverse(mirrored.subList(row * shaped.width(), (row + 1) * shaped.width()));
                }
                var reflected = CraftingInput.of(shaped.width(), shaped.height(), mirrored);
                if (!input.equals(reflected) && recipe.matches(reflected, level)) inputs.add(reflected);
            } else if (display instanceof ShapelessCraftingRecipeDisplay shapeless) {
                inputs.add(grid(shapeless.ingredients().stream().map(slot -> slot.resolveForFirstStack(context)).toList()));
            }
        }
        if (inputs.isEmpty()) inputs.add(specialInput(id, recipe, level));
        for (var input : inputs) {
            test.assertTrue(recipe.matches(input, level), "Representative input does not match " + id);
        }
        return inputs;
    }

    private static CraftingInput specialInput(Identifier id, CraftingRecipe recipe, ServerLevel level) {
        return switch (recipe) {
            case BannerDuplicateRecipe ignored -> {
                var blank = new ItemStack(BuiltInRegistries.ITEM.getValue(id.withPath(path -> path.replace("_duplicate", ""))));
                var patterned = blank.copy();
                var patterns = level.registryAccess().lookupOrThrow(Registries.BANNER_PATTERN);
                patterned.set(DataComponents.BANNER_PATTERNS, new BannerPatternLayers.Builder()
                        .add(patterns.getOrThrow(BannerPatterns.STRIPE_CENTER), DyeColor.RED).build());
                yield grid(List.of(patterned, blank));
            }
            case BookCloningRecipe ignored -> {
                var written = new ItemStack(Items.WRITTEN_BOOK);
                written.set(DataComponents.WRITTEN_BOOK_CONTENT, WrittenBookContent.EMPTY);
                yield grid(List.of(written, new ItemStack(Items.WRITABLE_BOOK)));
            }
            case DecoratedPotRecipe ignored -> grid(Items.AIR, Items.BRICK, Items.AIR,
                    Items.BRICK, Items.AIR, Items.BRICK, Items.AIR, Items.BRICK, Items.AIR);
            case FireworkRocketRecipe ignored -> grid(Items.PAPER, Items.GUNPOWDER);
            case FireworkStarRecipe ignored -> grid(Items.GUNPOWDER, Items.DYE.red());
            case FireworkStarFadeRecipe ignored -> grid(Items.FIREWORK_STAR, Items.DYE.red());
            case MapExtendingRecipe ignored -> {
                var slots = new ArrayList<>(Collections.nCopies(9, new ItemStack(Items.PAPER)));
                slots.set(4, MapItem.create(level, 0, 0, (byte) 0, false, false));
                yield grid(slots);
            }
            case RepairItemRecipe ignored -> grid(Items.IRON_PICKAXE, Items.IRON_PICKAXE);
            case ShieldDecorationRecipe ignored -> grid(Items.SHIELD, Items.BANNER.white());
            default -> throw new IllegalStateException("No representative crafting input for " + id);
        };
    }

    private static CraftingInput grid(Item... items) {
        return grid(Arrays.stream(items).map(item -> item == Items.AIR ? ItemStack.EMPTY : new ItemStack(item)).toList());
    }

    private static CraftingInput grid(List<ItemStack> items) {
        var slots = new ArrayList<>(items);
        while (slots.size() < 9) slots.add(ItemStack.EMPTY);
        return CraftingInput.of(3, 3, slots);
    }
}
