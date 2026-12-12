package dev.beatjap.battle;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.UUID;
import java.util.stream.IntStream;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.component.ItemContainerContents;
import net.neoforged.neoforge.capabilities.ItemCapability;

/** One-based deployment order across all waves. A filled post stays spent after its member leaves. */
public record BattlePost(int ordinal, Kind kind, Optional<UUID> member, ItemContainerContents kit) {
    private static final ItemCapability<ItemContainerContents, Void> KIT =
            ItemCapability.createVoid(Identifier.parse("beatjapgun:battle_kit"), ItemContainerContents.class);
    static final Codec<BattlePost> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(1, BattleConfig.MAX_FORCE).fieldOf("ordinal").forGetter(BattlePost::ordinal),
            StringRepresentable.fromEnum(Kind::values).fieldOf("kind").forGetter(BattlePost::kind),
            UUIDUtil.CODEC.optionalFieldOf("member").forGetter(BattlePost::member),
            // Removing the optional item provider must not invalidate the battle.
            ItemContainerContents.CODEC.lenientOptionalFieldOf("kit", ItemContainerContents.EMPTY).forGetter(BattlePost::kit)
    ).apply(instance, BattlePost::new));
    private static final List<Kind> GUNS = List.of(Kind.TYPE92_INFANTRY_GUN, Kind.TYPE41_MOUNTAIN_GUN, Kind.TYPE94_37MM_AT_GUN);

    public enum Kind implements StringRepresentable {
        TYPE92_HMG, TYPE89_DISCHARGER, TYPE92_INFANTRY_GUN, TYPE41_MOUNTAIN_GUN, TYPE94_37MM_AT_GUN, TYPE96_150MM_HOWITZER;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }

        private ItemContainerContents createKit() {
            var id = Identifier.fromNamespaceAndPath("beatjapgun", getSerializedName());
            return BuiltInRegistries.ITEM.getOptional(id)
                    .map(item -> KIT.getCapability(item.getDefaultInstance(), null)).orElse(ItemContainerContents.EMPTY);
        }
    }

    public BattlePost(int ordinal, Kind kind, Optional<UUID> member) {
        this(ordinal, kind, member, ItemContainerContents.EMPTY);
    }

    public boolean hasKit() {
        return kit.size() != 0;
    }

    BattlePost assign(UUID uuid, boolean issueKit) {
        return new BattlePost(ordinal, kind, Optional.of(uuid), issueKit ? kind.createKit() : ItemContainerContents.EMPTY);
    }

    BattlePost withoutKit() {
        return new BattlePost(ordinal, kind, member);
    }

    static List<BattlePost> plan(UUID id, String suffix, int size, int waveSize) {
        var random = RandomSource.create(id.getMostSignificantBits() ^ id.getLeastSignificantBits());
        var kinds = quotas(suffix, size, random);
        int waves = Math.ceilDiv(size, waveSize);
        int firstWave = random.nextInt(waves);
        var ordinals = new ArrayList<Integer>();
        // Visit each wave once per round, working back from its last member (the sapper).
        for (int i = 0; i < waves * (waveSize - 1) && ordinals.size() < kinds.size(); i++) {
            int start = (firstWave + i) % waves * waveSize;
            int sapper = Math.min(start + waveSize, size);
            int ordinal = sapper - 1 - i / waves;
            if (ordinal > start) ordinals.add(ordinal);
        }
        ordinals.sort(null);
        return IntStream.range(0, ordinals.size())
                .mapToObj(i -> new BattlePost(ordinals.get(i), kinds.get(i), Optional.empty())).toList();
    }

    private static List<Kind> quotas(String suffix, int size, RandomSource random) {
        if (suffix.equals("skirmish")) {
            return List.of(random.nextBoolean() ? Kind.TYPE92_HMG : Kind.TYPE89_DISCHARGER);
        }
        if (suffix.equals("battle")) {
            return List.of(Kind.TYPE92_HMG, Kind.TYPE89_DISCHARGER, GUNS.getFirst());
        }
        int first = Math.max(BattleConfig.SMALL_THRESHOLD.get(), BattleConfig.LARGE_THRESHOLD.get()) + 1;
        int rounds = 2 + (size - first) / 10;
        var kinds = new ArrayList<Kind>();
        for (int i = 0; i < rounds; i++) {
            kinds.add(Kind.TYPE92_HMG);
            if (i < rounds - 1) kinds.add(Kind.TYPE89_DISCHARGER);
            kinds.add(GUNS.get(i % GUNS.size()));
            kinds.add(Kind.TYPE96_150MM_HOWITZER);
        }
        return kinds;
    }
}
