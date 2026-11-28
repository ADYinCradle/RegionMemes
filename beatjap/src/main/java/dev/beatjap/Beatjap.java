package dev.beatjap;

import dev.beatjap.soldier.JapaneseGasSoldier;
import dev.beatjap.soldier.JapaneseSoldier;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.SpawnEggItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(Beatjap.MOD_ID)
public final class Beatjap {
    public static final String MOD_ID = "beatjap";
    public static final TagKey<EntityType<?>> JAPANESE_FACTION =
            TagKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath(MOD_ID, "japanese_faction"));

    private static final DeferredRegister.Entities ENTITIES = DeferredRegister.createEntities(MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<JapaneseSoldier>> JAPANESE_SOLDIER =
            ENTITIES.registerEntityType("japanese_soldier", JapaneseSoldier::new, MobCategory.MONSTER,
                    builder -> sizeAsSoldier(builder).noLootTable());
    public static final DeferredHolder<EntityType<?>, EntityType<JapaneseGasSoldier>> JAPANESE_GAS_SOLDIER =
            ENTITIES.registerEntityType("japanese_gas_soldier", JapaneseGasSoldier::new, MobCategory.MONSTER,
                    Beatjap::sizeAsSoldier);
    private static final DeferredItem<SpawnEggItem> JAPANESE_SOLDIER_SPAWN_EGG = ITEMS.registerItem(
            "japanese_soldier_spawn_egg", SpawnEggItem::new, properties -> properties.spawnEgg(JAPANESE_SOLDIER.get()));
    private static final DeferredItem<SpawnEggItem> JAPANESE_GAS_SOLDIER_SPAWN_EGG = ITEMS.registerItem(
            "japanese_gas_soldier_spawn_egg", SpawnEggItem::new, properties -> properties.spawnEgg(JAPANESE_GAS_SOLDIER.get()));

    public Beatjap(IEventBus modBus) {
        // Save data from before the split uses the original region mod's registry keys.
        ENTITIES.addAlias(Identifier.fromNamespaceAndPath("regional_memes", "japanese_soldier"),
                JAPANESE_SOLDIER.getId());
        ITEMS.addAlias(Identifier.fromNamespaceAndPath("regional_memes", "japanese_soldier_spawn_egg"),
                JAPANESE_SOLDIER_SPAWN_EGG.getId());
        ENTITIES.register(modBus);
        ITEMS.register(modBus);
        modBus.addListener(Beatjap::registerEntityAttributes);
        modBus.addListener(Beatjap::addToCreativeTab);
    }

    private static void registerEntityAttributes(EntityAttributeCreationEvent event) {
        event.put(JAPANESE_SOLDIER.get(), JapaneseSoldier.createAttributes().build());
        event.put(JAPANESE_GAS_SOLDIER.get(), JapaneseGasSoldier.createAttributes().build());
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.SPAWN_EGGS)) {
            event.accept(JAPANESE_SOLDIER_SPAWN_EGG);
            event.accept(JAPANESE_GAS_SOLDIER_SPAWN_EGG);
        }
    }

    private static <T extends JapaneseSoldier> EntityType.Builder<T> sizeAsSoldier(EntityType.Builder<T> builder) {
        var playerDimensions = EntityTypes.PLAYER.getDimensions();
        return builder.sized(playerDimensions.width(), playerDimensions.height())
                .eyeHeight(playerDimensions.eyeHeight()).clientTrackingRange(8).notInPeaceful();
    }
}
