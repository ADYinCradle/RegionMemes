package dev.beatjapgun.compat;

import com.mojang.datafixers.util.Pair;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.BattlePlacement;
import dev.beatjapgun.emplaced.BattleStock;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.emplaced.Emplacements;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.BiFunction;
import java.util.function.Function;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.capabilities.ItemCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import net.neoforged.neoforge.registries.RegisterEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class BattleKits {
    private static final ItemCapability<ItemContainerContents, Void> KIT =
            ItemCapability.createVoid(Armory.id("battle_kit"), ItemContainerContents.class);

    private BattleKits() {}

    @SubscribeEvent
    public static void attachments(RegisterEvent event) {
        event.register(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Armory.id("battle_stock"), () -> BattleStock.TYPE);
    }

    @SubscribeEvent
    public static void register(RegisterCapabilitiesEvent event) {
        var deploy = ItemCapability.create(Armory.id("battle_deploy"), BiFunction.class, Mob.class);
        var duty = BlockCapability.create(Armory.id("battle_duty"), Function.class, UUID.class);
        event.registerBlockEntity(duty, Emplacements.TYPE.get(), (station, battle) ->
                (Function<Mob, Pair<BlockPos, Runnable>>) soldier -> BattleStock.order(station, battle, soldier));
        var exit = BlockCapability.create(Armory.id("battle_exit"), BiConsumer.class, UUID.class);
        event.registerBlockEntity(exit, Emplacements.TYPE.get(), (station, battle) ->
                (BiConsumer<UUID, Boolean>) (member, withdraw) -> BattleStock.exit(station, battle, member, withdraw));
        for (var kind : List.of(Kind.TYPE92_HMG, Kind.TYPE89_DISCHARGER, Kind.TYPE92_INFANTRY_GUN,
                Kind.TYPE41_MOUNTAIN_GUN, Kind.TYPE94_37MM_AT_GUN, Kind.TYPE96_150MM_HOWITZER)) {
            var item = BuiltInRegistries.ITEM.getValue(Armory.id(kind.id()));
            event.registerItem(KIT, (equipment, unused) -> create(equipment, kind), item);
            event.registerItem(deploy, (equipment, soldier) -> (BiFunction<UUID, ItemContainerContents, BlockPos>)
                    (battle, kit) -> BattlePlacement.place(soldier, battle, kind, kit), item);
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
