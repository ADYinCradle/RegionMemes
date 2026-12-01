package dev.beatjap.soldier;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import dev.beatjap.content.BeatjapContent;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

final class PatrolPasses extends SavedData {
    private static final int SIGHT_GRACE_TICKS = 40;
    private static final Codec<PatrolPasses> CODEC = Encounter.CODEC.listOf().fieldOf("encounters").codec()
            .xmap(PatrolPasses::new, data -> List.copyOf(data.encounters.values()));
    private static final SavedDataType<PatrolPasses> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "patrol_passes"), () -> new PatrolPasses(List.of()), CODEC);

    private final Map<Pair, Encounter> encounters = new HashMap<>();

    private PatrolPasses(List<Encounter> encounters) {
        encounters.forEach(entry -> this.encounters.put(new Pair(entry.squad(), entry.player()), entry));
    }

    static PatrolPasses get(ServerLevel level) {
        return level.getServer().overworld().getDataStorage().computeIfAbsent(TYPE);
    }

    static void prune(ServerLevel overworld) {
        PatrolPasses data = overworld.getDataStorage().get(TYPE);
        if (data != null && data.encounters.values().removeIf(entry -> entry.expiresAt() <= overworld.getGameTime())) {
            data.setDirty();
        }
    }

    static int passSlot(Player player) {
        var inventory = player.getInventory();
        for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
            if (inventory.getItem(slot).is(BeatjapContent.LIANGMIN_PASS_FAKE.get())) {
                return slot;
            }
        }
        return -1;
    }

    boolean distrusts(UUID squad, ServerPlayer player) {
        Encounter known = encounters.get(new Pair(squad, player.getUUID()));
        return known != null && known.hostile() && known.expiresAt() > gameTime(player);
    }

    void see(UUID squad, ServerPlayer player) {
        var key = new Pair(squad, player.getUUID());
        long now = gameTime(player);
        Encounter known = encounters.get(key);
        if (known != null && known.expiresAt() > now) {
            // Continuous sight remains one encounter even after the minimum cooldown.
            if (known.expiresAt() < now + SIGHT_GRACE_TICKS) {
                remember(key, now + SIGHT_GRACE_TICKS, known.hostile());
            }
            return;
        }

        int slot = passSlot(player);
        if (slot < 0) {
            return;
        }

        boolean detected = player.level().getRandom().nextDouble() < SquadConfig.FAKE_PASS_DETECTION_CHANCE.get();
        remember(key, now + cooldown(), detected);
        if (detected) {
            if (SquadConfig.FAKE_PASS_CONFISCATE.get()) {
                player.getInventory().setItem(slot, ItemStack.EMPTY);
                player.getInventory().setChanged();
            }
            player.sendSystemMessage(Component.translatable("message.beatjap.liangmin_pass_fake.detected"));
        }
    }

    void provoke(UUID squad, ServerPlayer player) {
        remember(new Pair(squad, player.getUUID()), gameTime(player) + cooldown(), true);
    }

    private void remember(Pair key, long expiresAt, boolean hostile) {
        encounters.put(key, new Encounter(key.squad(), key.player(), expiresAt, hostile));
        setDirty();
    }

    private static int cooldown() {
        return Math.max(SIGHT_GRACE_TICKS, SquadConfig.FAKE_PASS_COOLDOWN_TICKS.get());
    }

    private static long gameTime(ServerPlayer player) {
        return player.level().getServer().overworld().getGameTime();
    }

    private record Pair(UUID squad, UUID player) {}

    private record Encounter(UUID squad, UUID player, long expiresAt, boolean hostile) {
        private static final Codec<Encounter> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                UUIDUtil.CODEC.fieldOf("squad").forGetter(Encounter::squad),
                UUIDUtil.CODEC.fieldOf("player").forGetter(Encounter::player),
                Codec.LONG.fieldOf("expires_at").forGetter(Encounter::expiresAt),
                Codec.BOOL.fieldOf("hostile").forGetter(Encounter::hostile)
        ).apply(instance, Encounter::new));
    }
}
