package dev.beatjap;

import dev.beatjap.ai.AiNpc;
import dev.beatjap.soldier.JapaneseSoldier;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.SpawnEggItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

@Mod(Beatjap.MOD_ID)
public final class Beatjap {
    public static final String MOD_ID = "beatjap";

    private static final DeferredRegister.Entities ENTITIES = DeferredRegister.createEntities(MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<JapaneseSoldier>> JAPANESE_SOLDIER =
            ENTITIES.registerEntityType("japanese_soldier", JapaneseSoldier::new, MobCategory.MONSTER, builder -> {
                var playerDimensions = EntityTypes.PLAYER.getDimensions();
                return builder.sized(playerDimensions.width(), playerDimensions.height())
                        .eyeHeight(playerDimensions.eyeHeight()).clientTrackingRange(8).notInPeaceful().noLootTable();
            });
    private static final DeferredItem<SpawnEggItem> JAPANESE_SOLDIER_SPAWN_EGG = ITEMS.registerItem(
            "japanese_soldier_spawn_egg", SpawnEggItem::new, properties -> properties.spawnEgg(JAPANESE_SOLDIER.get()));
    public static final DeferredHolder<EntityType<?>, EntityType<AiNpc>> DEEPSEEK = registerNpc("deepseek");
    public static final DeferredHolder<EntityType<?>, EntityType<AiNpc>> CLAUDE = registerNpc("claude");
    public static final DeferredHolder<EntityType<?>, EntityType<AiNpc>> CHATGPT = registerNpc("chatgpt");
    private static final List<DeferredHolder<EntityType<?>, EntityType<AiNpc>>> AI_NPCS =
            List.of(DEEPSEEK, CLAUDE, CHATGPT);
    private static final List<DeferredItem<SpawnEggItem>> AI_SPAWN_EGGS = AI_NPCS.stream()
            .map(npc -> ITEMS.registerItem(npc.getId().getPath() + "_spawn_egg",
                    SpawnEggItem::new, properties -> properties.spawnEgg(npc.get())))
            .toList();

    private static DeferredHolder<EntityType<?>, EntityType<AiNpc>> registerNpc(String name) {
        return ENTITIES.registerEntityType(name, AiNpc::new, MobCategory.CREATURE,
                builder -> builder.sized(0.7F, 1.98F).eyeHeight(1.63F).clientTrackingRange(10).noLootTable());
    }

    public Beatjap(IEventBus modBus) {
        // Save data from before the split uses the original region mod's registry keys.
        ENTITIES.addAlias(Identifier.fromNamespaceAndPath("regional_memes", "japanese_soldier"),
                JAPANESE_SOLDIER.getId());
        ITEMS.addAlias(Identifier.fromNamespaceAndPath("regional_memes", "japanese_soldier_spawn_egg"),
                JAPANESE_SOLDIER_SPAWN_EGG.getId());
        // Preserve entities saved with the standalone preview when upgrading to Beatjap.
        if (!ModList.get().isLoaded("prism_npcs")) {
            for (var npc : AI_NPCS) {
                ENTITIES.addAlias(Identifier.fromNamespaceAndPath("prism_npcs", npc.getId().getPath()), npc.getId());
            }
        }
        ENTITIES.register(modBus);
        ITEMS.register(modBus);
        modBus.addListener(Beatjap::registerEntityAttributes);
        modBus.addListener(Beatjap::addToCreativeTab);
    }

    private static void registerEntityAttributes(EntityAttributeCreationEvent event) {
        event.put(JAPANESE_SOLDIER.get(), JapaneseSoldier.createAttributes().build());
        for (var npc : AI_NPCS) {
            event.put(npc.get(), AiNpc.createAttributes().build());
        }
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.SPAWN_EGGS)) {
            event.accept(JAPANESE_SOLDIER_SPAWN_EGG);
            for (var egg : AI_SPAWN_EGGS) {
                event.accept(egg);
            }
        }
    }
}
