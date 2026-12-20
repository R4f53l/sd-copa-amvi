import { isApiError, useMatchesList, type Match } from '@copa/api-client';
import { useTheme } from 'expo-router';
import { ActivityIndicator, FlatList, StyleSheet, Text, View } from 'react-native';

const dateFormat = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short',
  timeStyle: 'short',
  timeZone: 'America/Fortaleza',
});

/**
 * Lista provisória que prova a integração app → API (critério de pronto da
 * Fase 0). Será substituída pelas telas do portal na Fase 1, já com os
 * componentes do design system.
 */
export default function MatchesScreen() {
  const { colors } = useTheme();
  const { data, isPending, error, refetch, isRefetching } = useMatchesList({ page: 1 });

  if (isPending) {
    return (
      <View style={styles.center}>
        <ActivityIndicator />
      </View>
    );
  }

  if (error) {
    const detail = isApiError(error) ? `status ${error.status}` : error.message;
    return (
      <View style={styles.center}>
        <Text style={{ color: colors.notification }}>
          Não foi possível carregar os jogos ({detail}).
        </Text>
      </View>
    );
  }

  const renderItem = ({ item }: { item: Match }) => (
    <View style={[styles.row, { borderBottomColor: colors.border }]}>
      <Text style={[styles.teams, { color: colors.text }]}>
        {item.home_team} {item.home_score ?? 0} × {item.away_score ?? 0} {item.away_team}
      </Text>
      <Text style={{ color: colors.text, opacity: 0.6 }}>
        {dateFormat.format(new Date(item.scheduled_at))}
      </Text>
    </View>
  );

  return (
    <FlatList
      data={data.results}
      keyExtractor={(match) => match.id}
      renderItem={renderItem}
      onRefresh={refetch}
      refreshing={isRefetching}
      contentInsetAdjustmentBehavior="automatic"
      ListEmptyComponent={
        <Text style={[styles.empty, { color: colors.text }]}>Nenhum jogo cadastrado.</Text>
      }
    />
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24 },
  row: { paddingHorizontal: 16, paddingVertical: 12, borderBottomWidth: StyleSheet.hairlineWidth },
  teams: { fontSize: 16, fontWeight: '600', marginBottom: 2 },
  empty: { textAlign: 'center', padding: 24, opacity: 0.6 },
});
