package dev.beatjapgun;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.RedesignItems;
import dev.beatjapgun.industry.ArsenalWorker;
import dev.beatjapgun.industry.CompressedGold;
import dev.beatjapgun.industry.GunTierConfig;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.GunTierUpgradeRecipe;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.AmmoPressBlock;
import dev.beatjapgun.industry.MachineLathe;
import dev.beatjapgun.industry.FittingItems;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(BeatjapGun.MOD_ID)
public final class BeatjapGun {
    public static final String MOD_ID = "beatjapgun";

    public BeatjapGun(IEventBus bus, ModContainer container) {
        var items = DeferredRegister.createItems(MOD_ID);
        Armory.register(items, bus);
        RedesignItems.register(items, bus);
        GunTierConfig.register(container);
        GunTierEffects.register(bus);
        GunTierUpgradeRecipe.register(bus);
        CompressedGold.register();
        AmmoPressBlock.register(bus);
        MachineLathe.register(bus);
        items.register(bus);
        SteelFurnaceBlock.register(bus);
        ArsenalWorker.register(bus);
        bus.addListener(FittingItems::setDefaults);
    }
}
