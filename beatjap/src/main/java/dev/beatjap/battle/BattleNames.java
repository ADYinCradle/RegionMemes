package dev.beatjap.battle;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.RandomSource;
import net.minecraft.util.profiling.ProfilerFiller;

final class BattleNames extends SimpleJsonResourceReloadListener<BattleNames.Table> {
    private static final String NUMERALS = "零一二三四五六七八九";
    private static final Table FALLBACK = new Table(List.of(new Place("李家", "Lijia")), List.of(new Place("庄", "zhuang")));
    private static Table names = FALLBACK;

    BattleNames() {
        super(Table.CODEC, FileToIdConverter.json("battle_names"));
    }

    @Override
    protected void apply(Map<Identifier, Table> resources, ResourceManager manager, ProfilerFiller profiler) {
        var tables = resources.entrySet().stream().filter(entry -> entry.getKey().getNamespace().equals(Beatjap.MOD_ID))
                .sorted(Comparator.comparing(entry -> entry.getKey().getPath())).map(Map.Entry::getValue).toList();
        names = tables.isEmpty() ? FALLBACK
                : new Table(tables.stream().flatMap(table -> table.prefixes().stream()).toList(),
                        tables.stream().flatMap(table -> table.suffixes().stream()).toList());
    }

    static Place choose(long worldSeed, long cell) {
        var random = RandomSource.create(worldSeed ^ Long.rotateLeft(cell * 0x9E3779B97F4A7C15L, 27));
        var prefix = names.prefixes().get(random.nextInt(names.prefixes().size()));
        var suffix = names.suffixes().get(random.nextInt(names.suffixes().size()));
        return new Place(prefix.zh() + suffix.zh(), prefix.en() + suffix.en());
    }

    static String suffix(int size) {
        int small = BattleConfig.SMALL_THRESHOLD.get();
        if (size <= small) {
            return "skirmish";
        }
        return size <= Math.max(small, BattleConfig.LARGE_THRESHOLD.get()) ? "battle" : "grand_battle";
    }

    static Component title(Place place, String suffix, int occurrence) {
        var localizedPlace = Component.translatableWithFallback("battle.beatjap.place", "%1$s", place.zh(), place.en());
        var name = Component.translatable("battle.beatjap.name." + suffix, localizedPlace);
        return occurrence == 1 ? name : Component.translatableWithFallback("battle.beatjap.repeat",
                "第%3$s次%1$s", name, occurrence, chineseNumber(occurrence));
    }

    private static String chineseNumber(int number) {
        if (number < 10) {
            return NUMERALS.substring(number, number + 1);
        }
        if (number >= 100) {
            return Integer.toString(number);
        }
        int tens = number / 10;
        int ones = number % 10;
        return (tens == 1 ? "" : chineseNumber(tens)) + "十" + (ones == 0 ? "" : chineseNumber(ones));
    }

    record Place(String zh, String en) {
        static final Codec<Place> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("zh").forGetter(Place::zh),
                Codec.STRING.fieldOf("en").forGetter(Place::en)
        ).apply(instance, Place::new));
    }

    record Table(List<Place> prefixes, List<Place> suffixes) {
        private static final Codec<List<Place>> PARTS = Place.CODEC.listOf(1, 4096);
        static final Codec<Table> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                PARTS.fieldOf("prefixes").forGetter(Table::prefixes),
                PARTS.fieldOf("suffixes").forGetter(Table::suffixes)
        ).apply(instance, Table::new));
    }
}
