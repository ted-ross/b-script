/*
Copyright © 2026 NAME HERE <EMAIL ADDRESS>
*/
package cmd

import (
	"fmt"
	"os"

	"github.com/spf13/cobra"
	"github.com/ted-ross/bscript/internal/structure"
)

// checkCmd represents the check command
var checkCmd = &cobra.Command{
	Use:          "check BLOCKFILE",
	Short:        "Validate the content of a block file",
	Long:         "Validate the content of a block file",
	Example:      "  bscript check myblock.yaml",
	Args:         cobra.ExactArgs(1),
	SilenceUsage: true,
	RunE: func(cmd *cobra.Command, args []string) error {
		text, err := os.ReadFile(args[0])
		if err != nil {
			return err
		}
		err = structure.ValidateBlock(text)
		if err != nil {
			return err
		}
		fmt.Fprintf(cmd.OutOrStdout(), "Block file is valid\n")
		return nil
	},
}

func init() {
	rootCmd.AddCommand(checkCmd)

	// Here you will define your flags and configuration settings.

	// Cobra supports Persistent Flags which will work for this command
	// and all subcommands, e.g.:
	// checkCmd.PersistentFlags().String("foo", "", "A help for foo")

	// Cobra supports local flags which will only run when this command
	// is called directly, e.g.:
	// checkCmd.Flags().BoolP("toggle", "t", false, "Help message for toggle")
}
