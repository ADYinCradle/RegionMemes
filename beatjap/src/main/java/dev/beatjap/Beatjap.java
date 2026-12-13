package dev.beatjap;

import dev.beatjap.battle.JapaneseBattles;
import dev.beatjap.capture.JapaneseCapture;
import dev.beatjap.content.BeatjapContent;
import dev.beatjap.recruit.Recruitment;
import dev.beatjap.skill.Skills;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.HostileSoldier;
import dev.beatjap.soldier.RuralGarrison;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierSquads;
import dev.beatjap.soldier.SoldierUnit;
import dev.beatjap.telephone.TelephoneNetwork;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.SpawnEggItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.AddPackFindersEvent;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(Beatjap.MOD_ID)
public final class Beatjap {
    public static final String MOD_ID = "beatjap";

    private static final DeferredRegister.Entities ENTITIES = DeferredRegister.createEntities(MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<FactionSoldier>> JAPANESE_SOLDIER =
            registerSoldier("japanese_soldier", SoldierFaction.RI);
    public static final DeferredHolder<EntityType<?>, EntityType<FactionSoldier>> NATIONALIST_SOLDIER =
            registerSoldier("nationalist_soldier", SoldierFaction.GUO);
    public static final DeferredHolder<EntityType<?>, EntityType<FactionSoldier>> COMMUNIST_SOLDIER =
            registerSoldier("communist_soldier", SoldierFaction.GONG);
    public static final DeferredHolder<EntityType<?>, EntityType<FactionSoldier>> PUPPET_SOLDIER =
            registerSoldier("puppet_soldier", SoldierFaction.WEI);
    private static final DeferredItem<SpawnEggItem> JAPANESE_SOLDIER_SPAWN_EGG = registerSpawnEgg(JAPANESE_SOLDIER);
    private static final DeferredItem<SpawnEggItem> NATIONALIST_SOLDIER_SPAWN_EGG = registerSpawnEgg(NATIONALIST_SOLDIER);
    private static final DeferredItem<SpawnEggItem> COMMUNIST_SOLDIER_SPAWN_EGG = registerSpawnEgg(COMMUNIST_SOLDIER);
    private static final DeferredItem<SpawnEggItem> PUPPET_SOLDIER_SPAWN_EGG = registerSpawnEgg(PUPPET_SOLDIER);

    public Beatjap(IEventBus modBus, ModContainer container) {
        // Save data from before the split uses the original region mod's registry keys.
        ENTITIES.addAlias(Identifier.fromNamespaceAndPath("regional_memes", "japanese_soldier"),
                JAPANESE_SOLDIER.getId());
        ITEMS.addAlias(Identifier.fromNamespaceAndPath("regional_memes", "japanese_soldier_spawn_egg"),
                JAPANESE_SOLDIER_SPAWN_EGG.getId());
        ENTITIES.register(modBus);
        ITEMS.register(modBus);
        BeatjapContent.register(modBus);
        TelephoneNetwork.register(modBus, container);
        Recruitment.register(modBus, container);
        Skills.register(modBus, container);
        SoldierSquads.register(container);
        RuralGarrison.register(modBus, container);
        JapaneseBattles.register(container);
        JapaneseCapture.register(container);
        modBus.addListener((AddPackFindersEvent event) -> event.addPackFinders(
                Identifier.fromNamespaceAndPath(MOD_ID, "resourcepacks/field_backpacks"), PackType.CLIENT_RESOURCES,
                Component.literal("行军背包 · Field Backpacks"), PackSource.BUILT_IN, true, Pack.Position.TOP));
        modBus.addListener(SoldierUnit::register);
        modBus.addListener(Beatjap::registerEntityAttributes);
        modBus.addListener(Beatjap::addToCreativeTab);
    }

    private static DeferredHolder<EntityType<?>, EntityType<FactionSoldier>> registerSoldier(String id, SoldierFaction faction) {
        boolean hostile = faction.attacksPlayers();
        return ENTITIES.registerEntityType(id, (type, level) -> hostile
                ? new HostileSoldier(type, level, faction) : new FactionSoldier(type, level, faction),
                hostile ? MobCategory.MONSTER : MobCategory.CREATURE, builder -> {
                    var playerDimensions = EntityTypes.PLAYER.getDimensions();
                    builder.sized(playerDimensions.width(), playerDimensions.height())
                            .eyeHeight(playerDimensions.eyeHeight()).clientTrackingRange(8).noLootTable();
                    return hostile ? builder.notInPeaceful() : builder;
                });
    }

    private static DeferredItem<SpawnEggItem> registerSpawnEgg(DeferredHolder<EntityType<?>, EntityType<FactionSoldier>> soldier) {
        return ITEMS.registerItem(soldier.getId().getPath() + "_spawn_egg", SpawnEggItem::new,
                properties -> properties.spawnEgg(soldier.get()));
    }

    private static void registerEntityAttributes(EntityAttributeCreationEvent event) {
        var attributes = FactionSoldier.createAttributes().build();
        event.put(JAPANESE_SOLDIER.get(), attributes);
        event.put(NATIONALIST_SOLDIER.get(), attributes);
        event.put(COMMUNIST_SOLDIER.get(), attributes);
        event.put(PUPPET_SOLDIER.get(), attributes);
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.SPAWN_EGGS)) {
            event.accept(JAPANESE_SOLDIER_SPAWN_EGG);
            event.accept(NATIONALIST_SOLDIER_SPAWN_EGG);
            event.accept(COMMUNIST_SOLDIER_SPAWN_EGG);
            event.accept(PUPPET_SOLDIER_SPAWN_EGG);
        }
    }
}
