package dev.beatjapgun.compat;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.emplaced.Emplacements;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.ItemCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class BattleKits {
    private static final ItemCapability<ItemContainerContents, Void> KIT =
            ItemCapability.createVoid(Armory.id("battle_kit"), ItemContainerContents.class);

    private BattleKits() {}

    @SubscribeEvent
    public static void register(RegisterCapabilitiesEvent event) {
        for (var kind : List.of(Kind.TYPE92_HMG, Kind.TYPE89_DISCHARGER, Kind.TYPE92_INFANTRY_GUN,
                Kind.TYPE41_MOUNTAIN_GUN, Kind.TYPE94_37MM_AT_GUN, Kind.TYPE96_150MM_HOWITZER)) {
            var item = BuiltInRegistries.ITEM.getValue(Armory.id(kind.id()));
            event.registerItem(KIT, (equipment, unused) -> create(equipment, kind), item);
        }
    }

    private static ItemContainerContents create(ItemStack equipment, Kind kind) {
        var stacks = new ArrayList<ItemStack>();
        stacks.add(equipment.copyWithCount(1));
        var ammo = kind.ammo().getDefaultInstance();
        int remaining = (kind.machineGun() ? 90 : 6) - equipment.getOrDefault(Emplacements.ROUNDS.get(), 0);
        while (remaining > 0) {
            int count = Math.min(remaining, ammo.getMaxStackSize());
            stacks.add(ammo.copyWithCount(count));
            remaining -= count;
        }
        return ItemContainerContents.fromItems(stacks);
    }
}
