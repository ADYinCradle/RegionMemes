package dev.regionalmemes.humor;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.biome.Biome;

public record Region(String name, String group, String villagerPrefix, Placement placement,
                     List<Neighbor> neighbors, List<Migrant> migrants, List<String> villageNames) {
    public static final ResourceKey<Registry<Region>> KEY = ResourceKey.createRegistryKey(Humor.id("region"));
    public static final Codec<Region> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("name").forGetter(Region::name),
            Codec.STRING.fieldOf("group").forGetter(Region::group),
            Codec.STRING.fieldOf("villager_prefix").forGetter(Region::villagerPrefix),
            Placement.CODEC.fieldOf("placement").forGetter(Region::placement),
            Neighbor.CODEC.listOf().optionalFieldOf("neighbors", List.of()).forGetter(Region::neighbors),
            Migrant.CODEC.listOf().optionalFieldOf("migrants", List.of()).forGetter(Region::migrants),
            Codec.STRING.listOf(1, 256).fieldOf("village_names").forGetter(Region::villageNames)
    ).apply(i, Region::new));

    public Component displayName() { return Component.translatable(name); }
    public Component signature() { return Component.translatable(villagerPrefix); }

    public enum Tier implements net.minecraft.util.StringRepresentable {
        RURAL("rural"), COUNTY("county"), CITY("city");

        public static final Codec<Tier> CODEC = net.minecraft.util.StringRepresentable.fromEnum(Tier::values);
        private final String id;
        Tier(String id) { this.id = id; }
        @Override public String getSerializedName() { return id; }
    }

    public record Placement(List<Identifier> biomeTags, List<Tier> tiers, int weight, boolean requireBiome) {
        static final Codec<Placement> CODEC = RecordCodecBuilder.create(i -> i.group(
                Identifier.CODEC.listOf().optionalFieldOf("biome_tags", List.of()).forGetter(Placement::biomeTags),
                Tier.CODEC.listOf().optionalFieldOf("tiers", List.of()).forGetter(Placement::tiers),
                Codec.intRange(1, 10000).optionalFieldOf("weight", 1).forGetter(Placement::weight),
                Codec.BOOL.optionalFieldOf("require_biome", false).forGetter(Placement::requireBiome)
        ).apply(i, Placement::new));

        boolean matches(Holder<Biome> biome, Tier tier) {
            return (tiers.isEmpty() || tiers.contains(tier)) && matchesBiome(biome);
        }

        boolean matchesBiome(Holder<Biome> biome) {
            return biomeTags.isEmpty() || biomeTags.stream().anyMatch(id -> biome.is(TagKey.create(Registries.BIOME, id)));
        }
    }

    public record Neighbor(Identifier region, int chunks, Optional<Identifier> meme) {
        public Neighbor(Identifier region, int chunks) { this(region, chunks, Optional.empty()); }

        static final Codec<Neighbor> CODEC = RecordCodecBuilder.create(i -> i.group(
                Identifier.CODEC.fieldOf("region").forGetter(Neighbor::region),
                Codec.intRange(1, 64).fieldOf("chunks").forGetter(Neighbor::chunks),
                Identifier.CODEC.optionalFieldOf("meme").forGetter(Neighbor::meme)
        ).apply(i, Neighbor::new));
    }

    public record Migrant(double chance, List<Identifier> destinations, List<Tier> tiers, List<Identifier> professions,
                          Optional<Identifier> rule, List<String> roles, Optional<Identifier> meme) {
        public Migrant(double chance, List<Identifier> destinations, List<Tier> tiers, List<Identifier> professions) {
            this(chance, destinations, tiers, professions, Optional.empty(), List.of(), Optional.empty());
        }

        static final Codec<Migrant> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.doubleRange(0, 1).fieldOf("chance").forGetter(Migrant::chance),
                Identifier.CODEC.listOf().optionalFieldOf("destinations", List.of()).forGetter(Migrant::destinations),
                Tier.CODEC.listOf().optionalFieldOf("tiers", List.of()).forGetter(Migrant::tiers),
                Identifier.CODEC.listOf().optionalFieldOf("professions", List.of()).forGetter(Migrant::professions),
                Identifier.CODEC.optionalFieldOf("rule").forGetter(Migrant::rule),
                Codec.STRING.listOf().optionalFieldOf("roles", List.of()).forGetter(Migrant::roles),
                Identifier.CODEC.optionalFieldOf("meme").forGetter(Migrant::meme)
        ).apply(i, Migrant::new));

        boolean matches(Village village, Identifier profession) {
            return rule.map(Humor::active).orElse(true) && meme.map(Humor::enabled).orElse(true)
                    && (destinations.isEmpty() || destinations.contains(village.region()))
                    && (tiers.isEmpty() || tiers.contains(village.tier()))
                    && (professions.isEmpty() || professions.contains(profession));
        }
    }
}
