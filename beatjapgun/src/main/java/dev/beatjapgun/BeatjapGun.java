package dev.beatjapgun;

import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.RedesignItems;
import dev.beatjapgun.enchant.FlakLining;
import dev.beatjapgun.enchant.GunEnchantConfig;
import dev.beatjapgun.enchant.GunLoot;
import dev.beatjapgun.industry.ArsenalWorker;
import dev.beatjapgun.industry.CompressedGold;
import dev.beatjapgun.industry.GunTierConfig;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.GunTierUpgradeRecipe;
import dev.beatjapgun.industry.Quartermaster;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.AmmoPressBlock;
import dev.beatjapgun.industry.MachineLathe;
import dev.beatjapgun.industry.FittingItems;
import dev.beatjapgun.melee.MeleeConfig;
import dev.beatjapgun.particle.FireParticleConfig;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.PowerCableBlock;
import dev.beatjapgun.power.WirePostBlock;
import dev.beatjapgun.power.generator.GeneratorBlock;
import dev.beatjapgun.power.io.BeltLoaderBlock;
import dev.beatjapgun.power.io.ConveyorBeltBlock;
import dev.beatjapgun.power.io.DirectTransferConfig;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.ropeway.RopewayBlock;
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
        dev.beatjapgun.capture.DamagedBlank.register(items);
        RedesignItems.register(items, bus);
        ArmorPlates.register(bus);
        GunTierConfig.register(container);
        GunEnchantConfig.register(container);
        FlakLining.register();
        GunLoot.register();
        MeleeConfig.register(container);
        FireParticleConfig.register(container);
        DirectTransferConfig.register(container);
        ConveyorBeltBlock.register(bus, container);
        GunTierEffects.register(bus);
        GunTierUpgradeRecipe.register(bus);
        CompressedGold.register();
        AmmoPressBlock.register(bus, container);
        MachineLathe.register(bus);
        items.register(bus);
        SteelFurnaceBlock.register(bus);
        ArsenalWorker.register(bus);
        Quartermaster.register(bus);
        WirePostBlock.register(bus);
        PowerCableBlock.register(bus);
        BatteryBoxBlock.register(bus);
        GeneratorBlock.register(bus);
        ProcessorBlock.register(bus);
        BeltLoaderBlock.register(bus);
        RopewayBlock.register(bus);
        bus.addListener(FittingItems::setDefaults);
        dev.beatjapgun.emplaced.EmplacementConfig.register(container);
        dev.beatjapgun.emplaced.suppression.Suppression.register(bus, container);
    }
}
