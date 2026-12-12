package dev.beatjapgun.industry;

import dev.beatjapgun.armory.Armory;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.function.IntSupplier;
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
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.Tags;

enum AmmoPressBatch {
    RIFLE("rifle_ammo", 16),
    PISTOL("pistol_ammo", 32),
    MORTAR("mortar_shell_82mm", 2, Material.IRON.of(2), Material.POWDER.of(4)),
    DISCHARGER("type_89_discharger_round", 2, Material.IRON.of(1), Material.POWDER.of(2)),
    SMALL("shell_37mm", 2, Material.STEEL.of(1), Material.REDSTONE.of(2)),
    STANDARD("shell_standard", 2, Material.STEEL.of(2), Material.REDSTONE.of(4)),
    HEAVY("shell_heavy", 1, Material.STEEL.of(3), Material.REDSTONE.of(8)),
    SATCHEL("satchel_charge", 1, Material.WOOL.of(2), Material.REDSTONE.of(4), Material.TNT.of(1));

    static final AmmoPressBatch[] VALUES = values();
    static final ModConfigSpec SPEC = Settings.BUILDER.build();
    private static final int LEGACY_FE = 30, LEGACY_TICKS = 10;

    private static final class Settings {
        static final ModConfigSpec.Builder BUILDER = new ModConfigSpec.Builder();
        static final ModConfigSpec.IntValue COST = BUILDER.worldRestart().defineInRange("fe_per_tick", 30, 1, 512);
        static final ModConfigSpec.IntValue NORMAL = BUILDER.worldRestart().defineInRange("normal_ticks", 80, 1, 1200);
        static final ModConfigSpec.IntValue HEAVY = BUILDER.worldRestart().defineInRange("heavy_ticks", 160, 1, 1200);
    }

    enum Material {
        CASES("item.beatjapgun.cartridge_case", Armory.CARTRIDGE_CASE),
        POWDER("item.minecraft.gunpowder", () -> Items.GUNPOWDER),
        LEAD("ammo_press.beatjapgun.lead", TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", "ingots/lead"))),
        NUGGET("item.minecraft.iron_nugget", Tags.Items.NUGGETS_IRON),
        IRON("item.minecraft.iron_ingot", Tags.Items.INGOTS_IRON),
        STEEL("item.beatjapgun.steel_ingot", Armory.STEEL_INGOTS),
        REDSTONE("item.minecraft.redstone", Tags.Items.DUSTS_REDSTONE),
        WOOL("ammo_press.beatjapgun.wool", ItemTags.WOOL),
        TNT("block.minecraft.tnt", () -> Items.TNT);

        final String label;
        final Predicate<ItemStack> accepts;
        final Supplier<ItemStack> preview;

        Material(String label, Supplier<Item> item) {
            this.label = label;
            accepts = stack -> stack.is(item.get());
            preview = () -> item.get().getDefaultInstance();
        }

        Material(String label, TagKey<Item> tag) {
            this.label = label;
            accepts = stack -> stack.is(tag);
            preview = () -> {
                var entries = BuiltInRegistries.ITEM.getTagOrEmpty(tag).iterator();
                return entries.hasNext() ? entries.next().value().getDefaultInstance() : ItemStack.EMPTY;
            };
        }

        Cost of(int count) { return new Cost(this, () -> count); }
    }

    record Cost(Material material, IntSupplier amount) {
        int count() { return amount.getAsInt(); }

        Input configure() {
            var key = material.name().toLowerCase(Locale.ROOT);
            return new Input(new Cost(material, Settings.BUILDER.worldRestart().defineInRange(key, count(), 1, 64)));
        }
    }

    record Input(Cost... choices) {
        int cost(ItemStack stack) {
            for (var choice : choices) if (choice.material.accepts.test(stack)) return choice.count();
            return 0;
        }
    }

    final ResourceKey<Item> ammo;
    final boolean electricOnly;
    final List<Input> inputs;
    private final IntSupplier output;

    AmmoPressBatch(String id, int count) {
        ammo = ResourceKey.create(Registries.ITEM, Armory.id(id));
        electricOnly = false;
        output = () -> count;
        inputs = List.of(new Input(Material.CASES.of(16)), new Input(Material.POWDER.of(3)),
                new Input(Material.LEAD.of(1), Material.NUGGET.of(2)));
    }

    AmmoPressBatch(String id, int count, Cost... materials) {
        ammo = ResourceKey.create(Registries.ITEM, Armory.id(id));
        electricOnly = true;
        var builder = Settings.BUILDER.push(id);
        output = builder.worldRestart().defineInRange("output", count, 1, 64);
        inputs = Arrays.stream(materials).map(Cost::configure).toList();
        builder.pop();
    }

    static int capacity() {
        int longest = Math.max(Settings.NORMAL.get(), Settings.HEAVY.get());
        return 2 * Math.max(LEGACY_TICKS * LEGACY_FE, longest * Settings.COST.get());
    }

    static int maxInput() { return Math.max(LEGACY_FE, Settings.COST.get()); }
    int fePerTick() { return electricOnly ? Settings.COST.get() : LEGACY_FE; }
    int ticks() { return !electricOnly ? LEGACY_TICKS : this == HEAVY ? Settings.HEAVY.get() : Settings.NORMAL.get(); }
    ItemStack result() { return new ItemStack(BuiltInRegistries.ITEM.getValueOrThrow(ammo), output.getAsInt()); }
    boolean accepts(int slot, ItemStack stack) { return slot < inputs.size() && inputs.get(slot).cost(stack) > 0; }

    static AmmoPressBatch fromSave(String id) {
        for (var batch : VALUES) if (batch.ammo.identifier().getPath().equals(id)) return batch;
        return switch (id) {
            case "pistol_round", "ammo_763_mauser", "ammo_8x22_nambu", "ammo_45_acp",
                    "7.63", "8mm", "8 mm", ".45" -> PISTOL;
            default -> RIFLE;
        };
    }
}
