package dev.regionalmemes;

import net.minecraft.resources.Identifier;
import net.minecraft.world.item.CreativeModeTab;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Regional tabs own their icons and sort order. Dishes supply icons only for new tabs. */
final class DishTabs {
    private DishTabs() {}

    static void registerMissing(DeferredRegister<CreativeModeTab> tabs) {
        addIfMissing(tabs, "beijing", "douzhi");
        addIfMissing(tabs, "zhejiang", "stinky_amaranth");
        addIfMissing(tabs, "guizhou", "niubie_hotpot");
        addIfMissing(tabs, "fujian", "tusundong");
        addIfMissing(tabs, "guangxi", "luosifen");
        addIfMissing(tabs, "yunnan", "fried_bamboo_worms");
        addIfMissing(tabs, "henan", "preserved_egg");
        addIfMissing(tabs, "sichuan", "zheergen");
        addIfMissing(tabs, "shanghai", "salty_soy_milk");
    }

    private static void addIfMissing(DeferredRegister<CreativeModeTab> tabs, String region, String icon) {
        var id = Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, region);
        if (tabs.getEntries().stream().anyMatch(entry -> entry.getId().equals(id))) return;
        var dish = DeferredItem.createItem(Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, icon));
        RegionalMemes.registerRegion(region, dish, "itemGroup.regional_memes.cuisine." + region);
    }
}
