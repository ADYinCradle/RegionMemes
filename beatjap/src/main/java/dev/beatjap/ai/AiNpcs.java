package dev.beatjap.ai;

import dev.beatjap.Beatjap;
import java.util.List;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.SpawnEggItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class AiNpcs {
    private static final DeferredRegister.Entities ENTITIES = DeferredRegister.createEntities(Beatjap.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(Beatjap.MOD_ID);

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

    private AiNpcs() {}

    public static void register(IEventBus modBus) {
        // Preserve old saves without taking over IDs from installed standalone mods.
        for (String preview : List.of("prism_npcs", "portrait_npcs")) {
            if (ModList.get().isLoaded(preview)) continue;
            for (var npc : AI_NPCS) {
                ENTITIES.addAlias(Identifier.fromNamespaceAndPath(preview, npc.getId().getPath()), npc.getId());
            }
        }
        ENTITIES.register(modBus);
        ITEMS.register(modBus);
        modBus.addListener(AiNpcs::attributes);
        modBus.addListener(AiNpcs::spawnEggs);
    }

    private static void attributes(EntityAttributeCreationEvent event) {
        for (var npc : AI_NPCS) event.put(npc.get(), AiNpc.createAttributes().build());
    }

    private static void spawnEggs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.SPAWN_EGGS)) {
            for (var egg : AI_SPAWN_EGGS) event.accept(egg);
        }
    }
}
