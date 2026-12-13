package dev.regionmemes.checks;

import dev.regionalmemes.RegionalMemes;
import java.util.List;
import java.util.Map;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;

final class DishTabChecks {
    static final Map<String, String> SPECIALTIES = Map.ofEntries(
            Map.entry("beijing", "douzhi"),
            Map.entry("zhejiang", "stinky_amaranth"),
            Map.entry("guizhou", "niubie_hotpot"),
            Map.entry("fujian", "tusundong"),
            Map.entry("guangxi", "luosifen"),
            Map.entry("yunnan", "fried_bamboo_worms"),
            Map.entry("hunan", "stinky_tofu"),
            Map.entry("henan", "preserved_egg"),
            Map.entry("sichuan", "zheergen"),
            Map.entry("shanghai", "salty_soy_milk"));

    private DishTabChecks() {}

    static void verify(GameTestHelper test, CreativeModeTab.ItemDisplayParameters parameters,
            CreativeModeTab ingredients) {
        var foods = BuiltInRegistries.CREATIVE_MODE_TAB.getValueOrThrow(CreativeModeTabs.FOOD_AND_DRINKS);
        foods.buildContents(parameters);
        var functional = BuiltInRegistries.CREATIVE_MODE_TAB.getValueOrThrow(CreativeModeTabs.FUNCTIONAL_BLOCKS);
        functional.buildContents(parameters);
        for (var entry : SPECIALTIES.entrySet()) {
            var tab = BuiltInRegistries.CREATIVE_MODE_TAB.getOptional(id(entry.getKey())).orElseThrow();
            tab.buildContents(parameters);
            test.assertTrue(!tab.getIconItem().isEmpty(), "Missing region icon: " + entry.getKey());
            for (String dish : SPECIALTIES.values()) {
                checkCount(test, tab, dish, dish.equals(entry.getValue()) ? 1 : 0);
            }
            checkCount(test, foods, entry.getValue(), 1);
            checkCount(test, ingredients, entry.getValue(), 0);
        }
        for (String oldDish : List.of("table_dumpling", "stinky_fish", "cured_meat", "san_zhi",
                "fried_cicada", "soybean_paste")) {
            checkCount(test, foods, oldDish, 1);
        }
        for (String item : List.of("seed_oil", "dipping_sauce", "soybean_paste", "salt", "dumpling_wrapper")) {
            checkCount(test, ingredients, item, 1);
        }
        for (String item : List.of("rat_hutch", "cicada_bed", "fish_trap", "salt_pan")) {
            checkCount(test, functional, item, 1);
        }
    }

    private static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, path);
    }

    private static void checkCount(GameTestHelper test, CreativeModeTab tab, String path, int expected) {
        var item = BuiltInRegistries.ITEM.getOptional(id(path)).orElseThrow();
        long count = tab.getDisplayItems().stream().filter(stack -> stack.is(item)).count();
        test.assertTrue(count == expected, path + " in " + BuiltInRegistries.CREATIVE_MODE_TAB.getKey(tab)
                + ": expected " + expected + ", got " + count);
    }
}
