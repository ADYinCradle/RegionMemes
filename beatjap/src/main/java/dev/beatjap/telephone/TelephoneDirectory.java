package dev.beatjap.telephone;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

public final class TelephoneDirectory extends SavedData {
    private static final Codec<TelephoneDirectory> CODEC = Entry.CODEC.listOf().fieldOf("entries").codec()
            .xmap(TelephoneDirectory::new, TelephoneDirectory::entries);
    private static final SavedDataType<TelephoneDirectory> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "telephone_network"),
            () -> new TelephoneDirectory(List.of()), CODEC);

    private final Map<GlobalPos, Entry> entries = new HashMap<>();
    final Set<UUID> pendingLists = new HashSet<>();

    private TelephoneDirectory(List<Entry> entries) {
        entries.forEach(entry -> this.entries.put(entry.address(), entry));
    }

    public static TelephoneDirectory get(ServerLevel level) {
        return level.getServer().overworld().getDataStorage().computeIfAbsent(TYPE);
    }

    public static GlobalPos address(ServerLevel level, BlockPos pos) {
        return GlobalPos.of(level.dimension(), pos.immutable());
    }

    public Entry find(GlobalPos address) {
        return entries.get(address);
    }

    List<Entry> entries() {
        return List.copyOf(entries.values());
    }

    void put(Entry entry) {
        entries.put(entry.address(), entry);
        setDirty();
    }

    void remove(GlobalPos address) {
        if (entries.remove(address) != null) {
            setDirty();
        }
    }

    record Owner(UUID id, String name) {
        static final Codec<Owner> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                UUIDUtil.CODEC.fieldOf("uuid").forGetter(Owner::id),
                Codec.STRING.fieldOf("name").forGetter(Owner::name)
        ).apply(instance, Owner::new));
    }

    public record Entry(GlobalPos address, String name, Owner owner) {
        static final Codec<Entry> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                GlobalPos.MAP_CODEC.forGetter(Entry::address),
                Codec.STRING.fieldOf("name").forGetter(Entry::name),
                Owner.CODEC.fieldOf("owner").forGetter(Entry::owner)
        ).apply(instance, Entry::new));
    }
}
